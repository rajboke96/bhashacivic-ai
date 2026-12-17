from datetime import datetime, timezone
from pathlib import Path
import sys
import uuid

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from backend.config import (
    DB_PATH,
    DEPARTMENTS,
    DEPT_ANCHORS_PATH,
    DUPLICATE_THRESHOLD,
    IDS_PATH,
    VECTORS_PATH,
)
from backend.database import get_connection, init_db
from backend.embeddings import embed_batch
from backend.routing import classify_department

SEED_CSV = BASE_DIR / "data" / "seed_complaints.csv"

DEPARTMENT_ANCHORS = {
    "Hydraulic": [
        "Drinking water pipeline burst and clean tap water leaking",
        "Low water pressure and water supply shortage in taps",
        "Contaminated muddy drinking water supply",
        "पाण्याचा पाईप फुटला, पाणी पुरवठा कमी",
        "पानी की पाइपलाइन फटी, पीने के पानी की समस्या",
    ],
    "Roads": [
        "Deep potholes on asphalt road, broken footpath tiles, and damaged speed breaker",
        "Traffic signal not working, broken traffic light at junction, and traffic jam congestion",
        "Traffic police needed at busy intersection during rush hour",
        "रस्त्यावर मोठे खड्डे, तुटलेला फूटपाथ, वाहतूक कोंडी",
        "सड़क पर गड्ढे, ट्रैफिक सिग्नल खराब है, मुख्य चौराहे पर रोज जाम लगता है",
        "రద్దీ సమయంలో ట్రాఫిక్ జామ్, ట్రాఫిక్ సిగ్నల్ పనిచేయడం లేదు",
    ],
    "SWM": [
        "Overflowing garbage bin, uncollected trash heap, and garbage dumped in open plot",
        "Dirty public toilet not cleaned, lack of sanitation, filth causing flies and mosquitoes",
        "Blocked sewage line and dirty nali water overflowing near houses",
        "कचरा कुंडी भरली आहे, सार्वजनिक शौचालय अस्वच्छ, घाण आणि डास",
        "कचरे का ढेर, पब्लिक टॉयलेट गंदा है, सफाई नहीं होती, गंदगी और मच्छर, सीवेज लाइन ब्लॉक",
    ],
    "Electric": [
        "Streetlight not working and dark street at night",
        "Broken electric pole and hanging live electrical wire",
        "रस्त्यावरील दिवे बंद आहेत, अंधार",
        "स्ट्रीट लाइट बंद है, बिजली का तार लटक रहा है",
    ],
    "Storm Water Drain": [
        "Clogged storm water drain and choked rainwater gutter nallah",
        "Rainwater flooding underpass and monsoon waterlogging on street",
        "पावसाळी गटार तुंबले, पावसाचे पाणी रस्त्यावर साचले",
        "बरसाती नाला जाम है, बारिश में अंडरपास में जलभराव",
    ],
}


def build_department_anchors() -> np.ndarray:
    print("Building L2-normalized department anchor centroids via BharatGen param2-embedding...")
    centroids = []
    for dept in DEPARTMENTS:
        phrases = DEPARTMENT_ANCHORS[dept]
        vecs = embed_batch(phrases)
        centroid = np.mean(vecs, axis=0)
        norm = np.linalg.norm(centroid)
        if norm > 0:
            centroid = centroid / norm
        centroids.append(centroid)
    anchor_matrix = np.vstack(centroids).astype(np.float32)
    np.save(DEPT_ANCHORS_PATH, anchor_matrix)
    print(f"Saved department anchors to {DEPT_ANCHORS_PATH} with shape {anchor_matrix.shape}")
    return anchor_matrix


def ingest_seed_data() -> None:
    if not SEED_CSV.exists():
        raise FileNotFoundError(
            f"Seed dataset not found at {SEED_CSV}. Run `python scripts/prepare_seed.py` first."
        )

    # Reset SQLite DB & vector files cleanly
    for path in (DB_PATH, VECTORS_PATH, IDS_PATH):
        if path.exists():
            path.unlink()

    init_db()
    build_department_anchors()

    df = pd.read_csv(SEED_CSV)
    texts = df["text"].astype(str).tolist()
    wards = df["ward"].astype(str).tolist()

    print(f"Embedding {len(texts)} seed complaints in batches...")
    all_vecs = embed_batch(texts, batch_size=32)

    conn = get_connection()
    stored_vectors: list[np.ndarray] = []
    stored_ids: list[int] = []
    stored_wards: list[str] = []

    merged_count = 0
    unique_count = 0
    joint_count = 0
    review_count = 0
    now_iso = datetime.now(timezone.utc).isoformat()

    with conn:
        for idx, (text, ward, vec) in enumerate(zip(texts, wards, all_vecs)):
            matched_id = None
            matched_sim = -1.0

            # Ward-scoped semantic duplicate check
            if stored_vectors:
                ward_indices = [i for i, w in enumerate(stored_wards) if w == ward]
                if ward_indices:
                    cand_vecs = np.vstack([stored_vectors[i] for i in ward_indices])
                    sims = cand_vecs @ vec
                    best_local = int(np.argmax(sims))
                    best_sim = float(sims[best_local])
                    if best_sim >= DUPLICATE_THRESHOLD:
                        matched_id = stored_ids[ward_indices[best_local]]
                        matched_sim = best_sim

            if matched_id is not None:
                conn.execute(
                    "UPDATE complaints SET duplicate_count = duplicate_count + 1 WHERE id = ?",
                    (matched_id,),
                )
                conn.execute(
                    """
                    INSERT INTO complaint_duplicates (parent_complaint_id, text, similarity, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (matched_id, text, round(matched_sim, 4), now_iso),
                )
                merged_count += 1
            else:
                primary_dept, cc_dept, confidence, needs_review, _ = classify_department(vec)
                ticket_code = f"BMC-{uuid.uuid4().hex[:6].upper()}"
                cur = conn.execute(
                    """
                    INSERT INTO complaints (
                        ticket_code, text, ward, department, cc_department,
                        routing_confidence, needs_review, status, duplicate_count, created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, 'Open', 1, ?)
                    """,
                    (
                        ticket_code,
                        text,
                        ward,
                        primary_dept,
                        cc_dept,
                        round(confidence, 4),
                        int(needs_review),
                        now_iso,
                    ),
                )
                new_id = int(cur.lastrowid)
                stored_vectors.append(vec)
                stored_ids.append(new_id)
                stored_wards.append(ward)
                unique_count += 1
                if cc_dept is not None:
                    joint_count += 1
                if needs_review:
                    review_count += 1

    conn.close()

    vec_matrix = np.vstack(stored_vectors).astype(np.float32)
    id_array = np.array(stored_ids, dtype=np.int64)
    np.save(VECTORS_PATH, vec_matrix)
    np.save(IDS_PATH, id_array)

    print("\n--- Ingestion Complete ---")
    print(f"Total CSV rows processed    : {len(texts)}")
    print(f"Unique tickets created      : {unique_count}")
    print(f"Auto-merged duplicates      : {merged_count}")
    print(f"Cross-departmental (CC)     : {joint_count}/{unique_count} ({(joint_count / max(1, unique_count)) * 100:.1f}%)")
    print(f"Flagged for officer review  : {review_count}/{unique_count} ({(review_count / max(1, unique_count)) * 100:.1f}%)")
    print(f"Saved vector index          : {VECTORS_PATH} ({vec_matrix.shape})")


if __name__ == "__main__":
    ingest_seed_data()

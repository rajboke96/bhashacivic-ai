from pathlib import Path
import sys

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from backend.config import (
    DEPARTMENTS,
    DEPT_ANCHORS_PATH,
    DUPLICATE_THRESHOLD,
    MIN_RELEVANCE_SCORE,
    MULTI_DEPT_MARGIN,
)
from backend.embeddings import embed_batch

SEED_CSV = BASE_DIR / "data" / "seed_complaints.csv"


def evaluate_department_routing() -> None:
    print("1. Evaluating Zero-Shot Department Routing...")
    df = pd.read_csv(SEED_CSV)
    anchors = np.load(DEPT_ANCHORS_PATH)  # (5, 2048)

    texts = df["text"].astype(str).tolist()
    true_depts = df["department"].astype(str).tolist()

    vecs = embed_batch(texts, batch_size=32)  # (N, 2048)
    raw_scores = vecs @ anchors.T  # (N, 5)

    # Top-1 predictions
    pred_indices = np.argmax(raw_scores, axis=1)
    pred_depts = [DEPARTMENTS[int(i)] for i in pred_indices]

    correct = sum(p == t for p, t in zip(pred_depts, true_depts))
    total = len(true_depts)
    print(f"\n   Overall Zero-Shot Routing Accuracy: {(correct / total) * 100:.2f}% ({correct}/{total})")

    # Per-department accuracy breakdown
    for dept in DEPARTMENTS:
        dept_mask = [i for i, t in enumerate(true_depts) if t == dept]
        if not dept_mask:
            continue
        dept_correct = sum(pred_depts[i] == dept for i in dept_mask)
        print(f"   - {dept:<18}: {(dept_correct / len(dept_mask)) * 100:6.2f}% ({dept_correct}/{len(dept_mask)})")

    # Multi-Department Hit Rate (Primary + CC within MULTI_DEPT_MARGIN)
    sorted_idx = np.argsort(raw_scores, axis=1)[:, ::-1]
    top1_scores = raw_scores[np.arange(total), sorted_idx[:, 0]]
    top2_scores = raw_scores[np.arange(total), sorted_idx[:, 1]]
    has_cc = ((top1_scores - top2_scores) <= MULTI_DEPT_MARGIN) & (top2_scores >= MIN_RELEVANCE_SCORE)

    multi_hits = sum(
        true_depts[i]
        in (
            [DEPARTMENTS[sorted_idx[i, 0]], DEPARTMENTS[sorted_idx[i, 1]]]
            if has_cc[i]
            else [DEPARTMENTS[sorted_idx[i, 0]]]
        )
        for i in range(total)
    )
    print(f"\n   Multi-Dept Hit Rate (Primary + CC): {(multi_hits / total) * 100:.2f}% ({multi_hits}/{total})")
    print(f"   Cross-Departmental Tickets Flagged: {int(np.sum(has_cc))}/{total} ({np.mean(has_cc) * 100:.1f}%)")


def evaluate_cross_lingual_deduplication() -> None:
    print(f"\n2. Evaluating Cross-Lingual Duplicate Detection (Threshold = {DUPLICATE_THRESHOLD})...")

    # (complaint_a, complaint_b, is_duplicate)
    test_pairs = [
        # Positive cross-lingual duplicate pairs
        (
            "Drinking water pipe burst near Dadar station, clean water flowing on street",
            "दादर स्टेशन जवळ पिण्याच्या पाण्याचा पाईप फुटला आहे, रस्त्यावर पाणी वाहत आहे",
            True,
        ),
        (
            "Streetlight pole number 14 is not working since last three nights, total darkness",
            "पिछले तीन रातों से स्ट्रीट लाइट बंद है, पूरी सड़क पर अंधेरा है",
            True,
        ),
        (
            "Overflowing garbage bin outside market gate, bad smell and stray dogs",
            "मार्केट गेट के बाहर कचरा कुंडी भरी हुई है, बहुत बदबू आ रही है",
            True,
        ),
        (
            "Clogged storm water drain causing rainwater flooding in underpass",
            "वरसाती नाला जाम होने से अंडरपास में बारिश का पानी भर गया है",
            True,
        ),
        # Negative non-duplicate pairs (same area/topic words, genuinely different issues)
        (
            "Drinking water pipe burst near Dadar station",
            "Traffic signal not working near Dadar station",
            False,
        ),
        (
            "Streetlight not working on Linking Road",
            "Overflowing garbage bin on Linking Road",
            False,
        ),
        (
            "Deep pothole on main highway causing traffic jam",
            "No drinking water supply in apartment taps today",
            False,
        ),
        (
            "Live electric wire hanging dangerously near school gate",
            "Blocked rainwater drain overflowing near school gate",
            False,
        ),
    ]

    texts_a = [p[0] for p in test_pairs]
    texts_b = [p[1] for p in test_pairs]
    labels = [p[2] for p in test_pairs]

    vecs_a = embed_batch(texts_a)
    vecs_b = embed_batch(texts_b)
    sims = np.sum(vecs_a * vecs_b, axis=1)

    tp = sum(s >= DUPLICATE_THRESHOLD and y for s, y in zip(sims, labels))
    fp = sum(s >= DUPLICATE_THRESHOLD and not y for s, y in zip(sims, labels))
    tn = sum(s < DUPLICATE_THRESHOLD and not y for s, y in zip(sims, labels))
    fn = sum(s < DUPLICATE_THRESHOLD and y for s, y in zip(sims, labels))

    precision = tp / max(1, tp + fp)
    recall = tp / max(1, tp + fn)
    acc = (tp + tn) / len(labels)

    pos_sims = [s for s, y in zip(sims, labels) if y]
    neg_sims = [s for s, y in zip(sims, labels) if not y]

    print(f"   - Pairwise Accuracy : {acc * 100:.2f}% ({tp + tn}/{len(labels)})")
    print(f"   - Precision         : {precision * 100:.2f}%")
    print(f"   - Recall            : {recall * 100:.2f}%")
    print(f"   - Avg Positive Sim  : {np.mean(pos_sims):.4f} (cross-lingual duplicates)")
    print(f"   - Avg Negative Sim  : {np.mean(neg_sims):.4f} (distinct issues)")


def evaluate_cross_lingual_retrieval() -> None:
    print("\n3. Evaluating Cross-Lingual Semantic Retrieval...")

    corpus = [
        "Main drinking water pipeline burst and flooded the footpath",
        "Traffic signal broken at main highway junction causing heavy jam",
        "Garbage dump overflowing with foul smell and mosquitoes",
        "High voltage electric wire snapped and hanging on road",
        "Monsoon rainwater clogged inside storm water nallah",
    ]
    queries = [
        ("पाण्याचा मुख्य पाईप फुटला आहे", 0),
        ("चौराहे पर ट्रैफिक सिग्नल खराब है", 1),
        ("कचरे का ढेर लगा है और बदबू आ रही है", 2),
        ("बिजली का तार टूट कर सड़क पर लटक रहा है", 3),
        ("बरसाती नाला जाम हो गया है", 4),
    ]

    c_vecs = embed_batch(corpus)
    q_vecs = embed_batch([q[0] for q in queries])
    sim_matrix = q_vecs @ c_vecs.T

    r1 = 0
    r3 = 0
    for i, (_, expected_idx) in enumerate(queries):
        ranked = np.argsort(sim_matrix[i])[::-1]
        if ranked[0] == expected_idx:
            r1 += 1
        if expected_idx in ranked[:3]:
            r3 += 1

    print(f"   - Recall@1          : {(r1 / len(queries)) * 100:.2f}% ({r1}/{len(queries)})")
    print(f"   - Recall@3          : {(r3 / len(queries)) * 100:.2f}% ({r3}/{len(queries)})")


if __name__ == "__main__":
    evaluate_department_routing()
    evaluate_cross_lingual_deduplication()
    evaluate_cross_lingual_retrieval()

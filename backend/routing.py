import numpy as np
from fastapi import HTTPException

from backend.config import (
    DEPARTMENTS,
    DEPT_ANCHORS_PATH,
    IDS_PATH,
    MIN_RELEVANCE_SCORE,
    MULTI_DEPT_MARGIN,
    REVIEW_CONFIDENCE_THRESHOLD,
    VECTORS_PATH,
)


def load_vector_index() -> tuple[np.ndarray, np.ndarray]:
    if not VECTORS_PATH.exists() or not IDS_PATH.exists():
        return np.empty((0, 2048), dtype=np.float32), np.empty((0,), dtype=np.int64)
    return np.load(VECTORS_PATH), np.load(IDS_PATH)


def save_vector_index(vectors: np.ndarray, ids: np.ndarray) -> None:
    np.save(VECTORS_PATH, vectors.astype(np.float32))
    np.save(IDS_PATH, ids.astype(np.int64))


def classify_department(vec: np.ndarray) -> tuple[str, str | None, float, bool, dict[str, float]]:
    if not DEPT_ANCHORS_PATH.exists():
        raise HTTPException(
            status_code=503,
            detail="Department anchors not initialized. Run `python scripts/ingest.py` first.",
        )

    anchors = np.load(DEPT_ANCHORS_PATH)  # shape: (5, 2048)
    raw_scores = anchors @ vec

    # Temperature-scaled softmax (35.0)
    scaled = raw_scores * 35.0
    exp_scores = np.exp(scaled - np.max(scaled))
    probs = exp_scores / np.sum(exp_scores)

    sorted_indices = np.argsort(raw_scores)[::-1]
    best_idx = int(sorted_indices[0])
    second_idx = int(sorted_indices[1])

    top_raw = float(raw_scores[best_idx])
    second_raw = float(raw_scores[second_idx])
    confidence = float(probs[best_idx])
    scores_dict = {DEPARTMENTS[i]: round(float(probs[i]), 4) for i in range(len(DEPARTMENTS))}

    # Safeguard 1: Out-of-domain / low similarity -> General / Ward Office fallback
    if top_raw < MIN_RELEVANCE_SCORE:
        return "General / Ward Office", None, confidence, True, scores_dict

    primary_dept = DEPARTMENTS[best_idx]

    # Safeguard 2: At most 1 CC department when runner-up is close AND above relevance floor
    margin = top_raw - second_raw
    cc_dept = (
        DEPARTMENTS[second_idx]
        if (margin <= MULTI_DEPT_MARGIN and second_raw >= MIN_RELEVANCE_SCORE)
        else None
    )

    needs_review = confidence < REVIEW_CONFIDENCE_THRESHOLD
    return primary_dept, cc_dept, confidence, needs_review, scores_dict

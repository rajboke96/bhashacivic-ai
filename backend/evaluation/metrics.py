from pathlib import Path
import numpy as np
import pandas as pd

from backend.config import (
    DEPARTMENTS,
    DEPT_ANCHORS_PATH,
    DUPLICATE_THRESHOLD,
    MIN_RELEVANCE_SCORE,
    MULTI_DEPT_MARGIN,
)
from backend.embeddings import embed_batch
from backend.routing import classify_department
from backend.evaluation.test_cases import (
    DUPLICATE_TEST_PAIRS,
    KEYWORD_RULES,
    RETRIEVAL_CORPUS,
    RETRIEVAL_QUERIES,
)
from backend.config import BASE_DIR
SEED_CSV = BASE_DIR / "data" / "seed_complaints.csv"
SAMPLE_INDICES = [0, 25, 60, 120, 180, 240, 300, 360]


def keyword_classify(text: str) -> str:
    lower = text.lower()
    best_dept, best_hits = "General / Ward Office", 0
    for dept, kws in KEYWORD_RULES.items():
        hits = sum(1 for kw in kws if kw in lower)
        if hits > best_hits:
            best_dept, best_hits = dept, hits
    return best_dept


def evaluate_routing() -> dict:
    df = pd.read_csv(SEED_CSV)
    anchors = np.load(DEPT_ANCHORS_PATH)
    texts = df["text"].astype(str).tolist()
    true_depts = df["department"].astype(str).tolist()
    wards = df["ward"].astype(str).tolist()
    total = len(true_depts)

    vecs = embed_batch(texts, batch_size=32)
    raw_scores = vecs @ anchors.T
    pred_depts = [DEPARTMENTS[int(i)] for i in np.argmax(raw_scores, axis=1)]
    correct = sum(p == t for p, t in zip(pred_depts, true_depts))

    sorted_idx = np.argsort(raw_scores, axis=1)[:, ::-1]
    top1 = raw_scores[np.arange(total), sorted_idx[:, 0]]
    top2 = raw_scores[np.arange(total), sorted_idx[:, 1]]
    has_cc = ((top1 - top2) <= MULTI_DEPT_MARGIN) & (top2 >= MIN_RELEVANCE_SCORE)
    multi_hits = sum(
        true_depts[i]
        in (
            [DEPARTMENTS[sorted_idx[i, 0]], DEPARTMENTS[sorted_idx[i, 1]]]
            if has_cc[i]
            else [DEPARTMENTS[sorted_idx[i, 0]]]
        )
        for i in range(total)
    )

    kw_preds = [keyword_classify(t) for t in texts]
    kw_correct = sum(p == t for p, t in zip(kw_preds, true_depts))

    samples = []
    for idx in SAMPLE_INDICES:
        if idx < total:
            p_dept, cc_dept, conf, rev, _ = classify_department(vecs[idx])
            samples.append(
                {
                    "ward": wards[idx],
                    "query_text": texts[idx],
                    "ground_truth": true_depts[idx],
                    "predicted_primary": p_dept,
                    "predicted_cc": cc_dept,
                    "confidence": round(conf, 4),
                    "needs_review": rev,
                    "keyword_guess": kw_preds[idx],
                }
            )

    return {
        "total_samples": total,
        "top1_accuracy_pct": round((correct / total) * 100, 2),
        "top1_correct": correct,
        "multi_dept_hit_rate_pct": round((multi_hits / total) * 100, 2),
        "multi_dept_hits": multi_hits,
        "cc_flagged_count": int(np.sum(has_cc)),
        "cc_flagged_pct": round(float(np.mean(has_cc)) * 100, 1),
        "keyword_accuracy_pct": round((kw_correct / total) * 100, 2),
        "keyword_correct": kw_correct,
        "samples": samples,
    }


def evaluate_deduplication() -> dict:
    vecs_a = embed_batch([p[0] for p in DUPLICATE_TEST_PAIRS])
    vecs_b = embed_batch([p[1] for p in DUPLICATE_TEST_PAIRS])
    labels = [p[2] for p in DUPLICATE_TEST_PAIRS]
    sims = np.sum(vecs_a * vecs_b, axis=1)

    tp = sum(s >= DUPLICATE_THRESHOLD and y for s, y in zip(sims, labels))
    fp = sum(s >= DUPLICATE_THRESHOLD and not y for s, y in zip(sims, labels))
    tn = sum(s < DUPLICATE_THRESHOLD and not y for s, y in zip(sims, labels))
    fn = sum(s < DUPLICATE_THRESHOLD and y for s, y in zip(sims, labels))

    return {
        "threshold": DUPLICATE_THRESHOLD,
        "accuracy_pct": round(((tp + tn) / len(labels)) * 100, 2),
        "precision_pct": round((tp / max(1, tp + fp)) * 100, 2),
        "recall_pct": round((tp / max(1, tp + fn)) * 100, 2),
        "avg_pos_sim": round(float(np.mean([s for s, y in zip(sims, labels) if y])), 4),
        "avg_neg_sim": round(float(np.mean([s for s, y in zip(sims, labels) if not y])), 4),
    }


def evaluate_retrieval() -> dict:
    c_vecs = embed_batch(RETRIEVAL_CORPUS)
    q_vecs = embed_batch([q[0] for q in RETRIEVAL_QUERIES])
    sim_matrix = q_vecs @ c_vecs.T

    r1, r3, rows = 0, 0, []
    for i, (q_text, lang, exp_idx) in enumerate(RETRIEVAL_QUERIES):
        ranked = np.argsort(sim_matrix[i])[::-1]
        r1 += int(int(ranked[0]) == exp_idx)
        r3 += int(exp_idx in ranked[:3])
        rows.append(
            {
                "query": q_text,
                "language": lang,
                "returned": RETRIEVAL_CORPUS[int(ranked[0])],
                "similarity": round(float(sim_matrix[i][ranked[0]]), 4),
                "correct": int(ranked[0]) == exp_idx,
            }
        )

    return {
        "recall_at_1_pct": round((r1 / len(RETRIEVAL_QUERIES)) * 100, 2),
        "recall_at_3_pct": round((r3 / len(RETRIEVAL_QUERIES)) * 100, 2),
        "queries": rows,
    }

from datetime import datetime, timezone
from typing import Optional
import uuid

import numpy as np
from fastapi import APIRouter, HTTPException, Query

from backend.config import (
    DEPARTMENTS,
    DUPLICATE_THRESHOLD,
    MIN_RELEVANCE_SCORE,
    MULTI_DEPT_MARGIN,
    MUMBAI_WARDS,
    REVIEW_CONFIDENCE_THRESHOLD,
    VALID_DEPARTMENTS,
)
from backend.database import get_connection, row_to_complaint
from backend.embeddings import embed
from backend.routing import classify_department, load_vector_index, save_vector_index
from backend.schemas import ComplaintCreate, ComplaintUpdate, SemanticSearchRequest

router = APIRouter(prefix="/api")


@router.get("/health")
def health_check() -> dict:
    return {
        "status": "ok",
        "model": "bharatgenai/param2-embedding",
        "embedding_dim": 2048,
        "duplicate_threshold": DUPLICATE_THRESHOLD,
        "review_threshold": REVIEW_CONFIDENCE_THRESHOLD,
        "multi_dept_margin": MULTI_DEPT_MARGIN,
        "min_relevance_score": MIN_RELEVANCE_SCORE,
    }


@router.get("/meta")
def get_meta() -> dict:
    return {
        "departments": VALID_DEPARTMENTS,
        "core_departments": DEPARTMENTS,
        "wards": MUMBAI_WARDS,
    }


@router.get("/stats")
def get_stats() -> dict:
    conn = get_connection()
    total_unique = conn.execute("SELECT COUNT(*) FROM complaints").fetchone()[0]
    total_reports = conn.execute("SELECT COALESCE(SUM(duplicate_count), 0) FROM complaints").fetchone()[0]
    open_count = conn.execute("SELECT COUNT(*) FROM complaints WHERE status != 'Resolved'").fetchone()[0]
    resolved_count = conn.execute("SELECT COUNT(*) FROM complaints WHERE status = 'Resolved'").fetchone()[0]
    review_count = conn.execute(
        "SELECT COUNT(*) FROM complaints WHERE needs_review = 1 AND status != 'Resolved'"
    ).fetchone()[0]
    joint_count = conn.execute(
        "SELECT COUNT(*) FROM complaints WHERE cc_department IS NOT NULL"
    ).fetchone()[0]
    dedup_saved = max(0, total_reports - total_unique)

    dept_rows = conn.execute(
        """
        SELECT department, COUNT(*) as unique_tickets, COALESCE(SUM(duplicate_count), 0) as citizen_reports
        FROM complaints
        GROUP BY department
        ORDER BY citizen_reports DESC
        """
    ).fetchall()

    ward_rows = conn.execute(
        """
        SELECT ward, COUNT(*) as unique_tickets, COALESCE(SUM(duplicate_count), 0) as citizen_reports
        FROM complaints
        GROUP BY ward
        ORDER BY citizen_reports DESC
        LIMIT 8
        """
    ).fetchall()
    conn.close()

    return {
        "total_unique_tickets": total_unique,
        "total_citizen_reports": total_reports,
        "duplicates_merged": dedup_saved,
        "open_tickets": open_count,
        "resolved_tickets": resolved_count,
        "needs_review_count": review_count,
        "cross_departmental_count": joint_count,
        "by_department": [dict(r) for r in dept_rows],
        "top_wards": [dict(r) for r in ward_rows],
    }


@router.get("/complaints")
def list_complaints(
    ward: Optional[str] = Query(default=None),
    department: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    needs_review: Optional[bool] = Query(default=None),
    cross_departmental: Optional[bool] = Query(default=None),
    q: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
) -> dict:
    conn = get_connection()
    clauses, params = [], []

    if ward and ward != "ALL":
        clauses.append("ward = ?")
        params.append(ward)
    if department and department != "ALL":
        clauses.append("(department = ? OR cc_department = ?)")
        params.extend([department, department])
    if status and status != "ALL":
        clauses.append("status = ?")
        params.append(status)
    if needs_review is not None:
        clauses.append("needs_review = ?")
        params.append(int(needs_review))
    if cross_departmental:
        clauses.append("cc_department IS NOT NULL")
    if q and q.strip():
        clauses.append("(text LIKE ? OR ticket_code LIKE ? OR ward LIKE ?)")
        like_q = f"%{q.strip()}%"
        params.extend([like_q, like_q, like_q])

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sql = f"""
        SELECT * FROM complaints
        {where_sql}
        ORDER BY duplicate_count DESC, id DESC
        LIMIT ?
    """
    params.append(limit)
    rows = conn.execute(sql, params).fetchall()
    conn.close()

    return {"items": [row_to_complaint(r) for r in rows]}


@router.get("/complaints/{complaint_id}")
def get_complaint_detail(complaint_id: int) -> dict:
    conn = get_connection()
    row = conn.execute("SELECT * FROM complaints WHERE id = ?", (complaint_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Complaint not found")

    dups = conn.execute(
        """
        SELECT id, text, similarity, created_at
        FROM complaint_duplicates
        WHERE parent_complaint_id = ?
        ORDER BY id DESC
        """,
        (complaint_id,),
    ).fetchall()
    conn.close()

    item = row_to_complaint(row)
    item["duplicates"] = [dict(d) for d in dups]
    return item


@router.post("/complaints")
def create_complaint(payload: ComplaintCreate) -> dict:
    text = payload.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Complaint text cannot be empty.")

    vec = embed(text)
    now_iso = datetime.now(timezone.utc).isoformat()

    conn = get_connection()
    vectors, ids = load_vector_index()

    ward_rows = conn.execute("SELECT id FROM complaints WHERE ward = ?", (payload.ward,)).fetchall()
    ward_ids = {int(r["id"]) for r in ward_rows}

    best_match_id = None
    best_similarity = -1.0

    if len(ids) > 0 and ward_ids:
        mask = np.array([int(cid) in ward_ids for cid in ids], dtype=bool)
        if np.any(mask):
            ward_vecs = vectors[mask]
            ward_id_arr = ids[mask]
            sims = ward_vecs @ vec
            max_pos = int(np.argmax(sims))
            best_similarity = float(sims[max_pos])
            if best_similarity >= DUPLICATE_THRESHOLD:
                best_match_id = int(ward_id_arr[max_pos])

    if best_match_id is not None:
        with conn:
            conn.execute(
                "UPDATE complaints SET duplicate_count = duplicate_count + 1 WHERE id = ?",
                (best_match_id,),
            )
            conn.execute(
                """
                INSERT INTO complaint_duplicates (parent_complaint_id, text, similarity, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (best_match_id, text, round(best_similarity, 4), now_iso),
            )
        parent_row = conn.execute("SELECT * FROM complaints WHERE id = ?", (best_match_id,)).fetchone()
        conn.close()
        return {
            "action": "MERGED_DUPLICATE",
            "similarity": round(best_similarity, 4),
            "complaint": row_to_complaint(parent_row),
        }

    primary_dept, cc_dept, confidence, needs_review, scores_dict = classify_department(vec)
    ticket_code = f"BMC-{uuid.uuid4().hex[:6].upper()}"

    with conn:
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
                payload.ward,
                primary_dept,
                cc_dept,
                round(confidence, 4),
                int(needs_review),
                now_iso,
            ),
        )
        new_id = cur.lastrowid

    if len(ids) == 0:
        new_vectors = vec.reshape(1, -1)
        new_ids = np.array([new_id], dtype=np.int64)
    else:
        new_vectors = np.vstack([vectors, vec.reshape(1, -1)])
        new_ids = np.append(ids, new_id)
    save_vector_index(new_vectors, new_ids)

    created_row = conn.execute("SELECT * FROM complaints WHERE id = ?", (new_id,)).fetchone()
    conn.close()

    return {
        "action": "CREATED_NEW",
        "similarity": round(best_similarity, 4) if best_similarity > 0 else 0.0,
        "department_scores": scores_dict,
        "complaint": row_to_complaint(created_row),
    }


@router.patch("/complaints/{complaint_id}")
def update_complaint(complaint_id: int, payload: ComplaintUpdate) -> dict:
    conn = get_connection()
    existing = conn.execute("SELECT * FROM complaints WHERE id = ?", (complaint_id,)).fetchone()
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail="Complaint not found")

    updates, params = [], []

    if payload.status is not None:
        if payload.status not in {"Open", "In Progress", "Resolved"}:
            conn.close()
            raise HTTPException(status_code=400, detail="Invalid status value")
        updates.append("status = ?")
        params.append(payload.status)

    if payload.department is not None:
        if payload.department not in VALID_DEPARTMENTS:
            conn.close()
            raise HTTPException(status_code=400, detail="Invalid department value")
        updates.append("department = ?")
        params.append(payload.department)
        if existing["cc_department"] == payload.department:
            updates.append("cc_department = NULL")

    if payload.clear_cc:
        updates.append("cc_department = NULL")
    elif payload.cc_department is not None:
        if payload.cc_department not in DEPARTMENTS:
            conn.close()
            raise HTTPException(status_code=400, detail="Invalid cc_department value")
        updates.append("cc_department = ?")
        params.append(payload.cc_department)

    if payload.needs_review is not None:
        updates.append("needs_review = ?")
        params.append(int(payload.needs_review))
        if not updates:
            conn.close()
            return {"complaint": row_to_complaint(existing)}
        params.append(complaint_id)
        with conn:
            conn.execute(f"UPDATE complaints SET {', '.join(updates)} WHERE id = ?", params)
            updated = conn.execute("SELECT * FROM complaints WHERE id = ?", (complaint_id,)).fetchone()
            conn.close()
            return {"complaint": row_to_complaint(updated)}
        
@router.post("/search")
def semantic_search(payload: SemanticSearchRequest) -> dict:
    query = payload.query.strip()
    if not query:
        raise HTTPException(status_code=400, detail="Query cannot be empty")
    q_vec = embed(query)
    vectors, ids = load_vector_index()
    if len(ids) == 0:
        return {"results": []}
    sims = vectors @ q_vec
    top_indices = np.argsort(sims)[::-1][: payload.top_k]
    conn = get_connection()
    results = []
    for idx in top_indices:
        cid = int(ids[idx])
        score = float(sims[idx])
        row = conn.execute("SELECT * FROM complaints WHERE id = ?", (cid,)).fetchone()
        if row:
            item = row_to_complaint(row)
            item["search_similarity"] = round(score, 4)
            results.append(item)
    conn.close()
    return {"results": results}
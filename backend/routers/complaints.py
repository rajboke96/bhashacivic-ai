from datetime import datetime, timezone
from typing import Optional
import uuid

import numpy as np
from fastapi import APIRouter, HTTPException, Query

from backend.config import DEPARTMENTS, DUPLICATE_THRESHOLD, VALID_DEPARTMENTS
from backend.database import get_connection, row_to_complaint
from backend.embeddings import embed
from backend.routing import classify_department, load_vector_index, save_vector_index
from backend.schemas import ComplaintCreate, ComplaintUpdate

router = APIRouter(prefix="/complaints", tags=["Complaints"])


@router.get("")
def list_complaints(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=100),
    department: Optional[str] = Query(default=None),
    review_filter: Optional[str] = Query(
        default=None,
        pattern="^(NEEDS_REVIEW|PENDING|APPROVED)$",
    ),
    ticket_query: Optional[str] = Query(default=None),
    ward: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    needs_review: Optional[bool] = Query(default=None),
    cross_departmental: Optional[bool] = Query(default=None),
    q: Optional[str] = Query(default=None),
) -> dict:
    conn = get_connection()
    clauses, params = [], []

    if department and department != "ALL":
        clauses.append("(department = ? OR cc_department = ?)")
        params.extend([department, department])
    if review_filter == "NEEDS_REVIEW":
        clauses.append("needs_review = 1")
    elif review_filter == "PENDING":
        clauses.append("status = 'Open' AND needs_review = 1")
    elif review_filter == "APPROVED":
        clauses.append("UPPER(status) = 'APPROVED'")
    if ticket_query and ticket_query.strip():
        query = ticket_query.strip()
        if query.isdigit():
            clauses.append("id = ?")
            params.append(query)
        else:
            clauses.append("ticket_code LIKE ? COLLATE NOCASE")
            params.append(f"%{query}%")
    if ward and ward != "ALL":
        clauses.append("ward = ?")
        params.append(ward)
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
    total = conn.execute(
        f"SELECT COUNT(*) FROM complaints {where_sql}",
        params,
    ).fetchone()[0]
    offset = (page - 1) * limit
    rows = conn.execute(
        f"""
        SELECT * FROM complaints
        {where_sql}
        ORDER BY duplicate_count DESC, id DESC
        LIMIT ?
        OFFSET ?
        """,
        [*params, limit, offset],
    ).fetchall()
    stats_row = conn.execute(
        """
        SELECT
            COUNT(*) AS total,
            COALESCE(SUM(CASE WHEN cc_department IS NOT NULL THEN 1 ELSE 0 END), 0) AS cc,
            COALESCE(SUM(CASE WHEN duplicate_count > 1 THEN 1 ELSE 0 END), 0) AS duplicates,
            COALESCE(SUM(CASE WHEN needs_review = 0 AND UPPER(status) != 'APPROVED' THEN 1 ELSE 0 END), 0) AS auto_routed,
            COALESCE(SUM(CASE WHEN UPPER(status) = 'APPROVED' THEN 1 ELSE 0 END), 0) AS approved,
            COALESCE(SUM(CASE WHEN needs_review = 1 THEN 1 ELSE 0 END), 0) AS needs_review
        FROM complaints
        """
    ).fetchone()
    conn.close()

    return {
        "complaints": [row_to_complaint(row) for row in rows],
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": (total + limit - 1) // limit,
        "stats": dict(stats_row),
    }


@router.get("/{complaint_id}")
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


@router.post("")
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


@router.patch("/{complaint_id}")
def update_complaint(complaint_id: int, payload: ComplaintUpdate) -> dict:
    conn = get_connection()
    existing = conn.execute("SELECT * FROM complaints WHERE id = ?", (complaint_id,)).fetchone()
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail="Complaint not found")

    changes = payload.model_dump(exclude_unset=True)

    if "status" in changes and changes["status"] is not None:
        if changes["status"] not in {"Open", "In Progress", "Resolved", "APPROVED"}:
            conn.close()
            raise HTTPException(status_code=400, detail="Invalid status value")

    if "department" in changes:
        if changes["department"] not in VALID_DEPARTMENTS:
            conn.close()
            raise HTTPException(status_code=400, detail="Invalid department value")

    department = changes.get("department", existing["department"])
    cc_department = changes.get("cc_department", existing["cc_department"])
    clear_cc = changes.get("clear_cc", False) and "cc_department" not in changes
    if clear_cc or cc_department == department:
        cc_department = None
    elif cc_department is not None and cc_department not in DEPARTMENTS:
        conn.close()
        raise HTTPException(status_code=400, detail="Invalid cc_department value")

    updates, params = [], []
    if "status" in changes and changes["status"] is not None:
        updates.append("status = ?")
        params.append(changes["status"])
    if "department" in changes and changes["department"] is not None:
        updates.append("department = ?")
        params.append(department)
    if "cc_department" in changes or clear_cc or (
        "department" in changes and existing["cc_department"] == department
    ):
        updates.append("cc_department = ?")
        params.append(cc_department)

    updates.append("needs_review = 0")

    params.append(complaint_id)
    with conn:
        conn.execute(f"UPDATE complaints SET {', '.join(updates)} WHERE id = ?", params)

    updated = conn.execute("SELECT * FROM complaints WHERE id = ?", (complaint_id,)).fetchone()
    conn.close()
    return {"complaint": row_to_complaint(updated)}

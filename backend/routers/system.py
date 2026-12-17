import json

from fastapi import APIRouter
from fastapi import HTTPException

from backend.config import (
    BENCHMARK_RESULTS_PATH,
    DEPARTMENTS,
    DUPLICATE_THRESHOLD,
    MIN_RELEVANCE_SCORE,
    MULTI_DEPT_MARGIN,
    MUMBAI_WARDS,
    REVIEW_CONFIDENCE_THRESHOLD,
    VALID_DEPARTMENTS,
)
from backend.database import get_connection

router = APIRouter(tags=["System & Stats"])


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


@router.get("/benchmark")
def get_benchmark() -> dict:
    if not BENCHMARK_RESULTS_PATH.is_file():
        raise HTTPException(status_code=404, detail="Benchmark results are not available")
    with BENCHMARK_RESULTS_PATH.open(encoding="utf-8") as results_file:
        return json.load(results_file)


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

import sqlite3
from typing import Any

from backend.config import DB_PATH


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def init_db() -> None:
    conn = get_connection()
    with conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS complaints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_code TEXT UNIQUE NOT NULL,
                text TEXT NOT NULL,
                ward TEXT NOT NULL,
                department TEXT NOT NULL,
                cc_department TEXT,
                routing_confidence REAL NOT NULL,
                needs_review INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'Open',
                duplicate_count INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS complaint_duplicates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                parent_complaint_id INTEGER NOT NULL,
                text TEXT NOT NULL,
                similarity REAL NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (parent_complaint_id) REFERENCES complaints(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_complaints_ward ON complaints(ward);
            CREATE INDEX IF NOT EXISTS idx_complaints_dept ON complaints(department);
            CREATE INDEX IF NOT EXISTS idx_complaints_status ON complaints(status);
            """
        )
        cols = [row["name"] for row in conn.execute("PRAGMA table_info(complaints)").fetchall()]
        if "cc_department" not in cols:
            conn.execute("ALTER TABLE complaints ADD COLUMN cc_department TEXT;")
    conn.close()


def row_to_complaint(row: sqlite3.Row) -> dict[str, Any]:
    data = dict(row)
    data["needs_review"] = bool(data["needs_review"])
    cc = data.get("cc_department")
    data["assigned_departments"] = [data["department"], cc] if cc else [data["department"]]
    return data

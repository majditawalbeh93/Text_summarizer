# core/storage.py
import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path("copilot_history.db")


def _get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doc_name TEXT NOT NULL,
            created_at TEXT NOT NULL,
            words_count INTEGER,
            report_md TEXT
        )
        """
    )
    return conn


def save_session_report(doc_name: str, words_count: int, report_md: str):
    """حفظ آخر 5 تقارير محلياً في SQLite بأمان."""
    if not report_md:
        return
    try:
        with _get_conn() as conn:
            conn.execute(
                "INSERT INTO sessions (doc_name, created_at, words_count, report_md) VALUES (?, ?, ?, ?)",
                (doc_name, datetime.now().strftime("%Y-%m-%d %H:%M"), words_count, report_md),
            )
            # الإبقاء على آخر 5 جلسات فقط
            conn.execute(
                "DELETE FROM sessions WHERE id NOT IN (SELECT id FROM sessions ORDER BY id DESC LIMIT 5)"
            )
    except Exception:
        pass


def load_recent_sessions() -> list[dict]:
    """استرجاع آخر 5 تقارير محفوظة."""
    try:
        if not DB_PATH.exists():
            return []
        with _get_conn() as conn:
            rows = conn.execute(
                "SELECT id, doc_name, created_at, words_count, report_md FROM sessions ORDER BY id DESC LIMIT 5"
            ).fetchall()
        return [
            {
                "id": r[0],
                "doc_name": r[1],
                "created_at": r[2],
                "words_count": r[3],
                "report_md": r[4],
            }
            for r in rows
        ]
    except Exception:
        return []
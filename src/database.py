import sqlite3
import logging
from contextlib import contextmanager
from config import DB_PATH

logger = logging.getLogger(__name__)


@contextmanager
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date_text TEXT,
                draw_date TEXT,
                n1 INTEGER,
                n2 INTEGER,
                n3 INTEGER,
                n4 INTEGER,
                n5 INTEGER,
                bonus INTEGER,
                UNIQUE(date_text)
            )
        """)
        conn.commit()


def insert_results(results):
    new_count = 0
    with get_connection() as conn:
        for res in results:
            try:
                cursor = conn.execute("""
                    INSERT OR IGNORE INTO results
                    (date_text, draw_date, n1, n2, n3, n4, n5, bonus)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    res["date_text"], res.get("draw_date"),
                    res["n1"], res["n2"], res["n3"], res["n4"], res["n5"],
                    res["bonus"],
                ))
                if cursor.rowcount > 0:
                    new_count += 1
            except Exception as e:
                logger.error(f"Error inserting record: {e}")
        conn.commit()
    return new_count

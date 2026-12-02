from __future__ import annotations

from pathlib import Path
import sqlite3

PROJECT_ROOT = Path(r"F:\VS saves\Project_ImageProcessing")
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "omr_results.db"


def get_connection(db_path: str | Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: str | Path = DEFAULT_DB_PATH) -> Path:
    path = Path(db_path)
    conn = get_connection(path)
    try:
        conn.executescript(Path(__file__).with_name("schema").read_text(encoding="utf-8-sig"))
        conn.commit()
    finally:
        conn.close()
    return path

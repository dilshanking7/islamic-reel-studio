from __future__ import annotations
import sqlite3, json
from contextlib import contextmanager
from .config import DB_PATH, DATA_DIR, START_DAY, STATE_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS drafts (
 id TEXT PRIMARY KEY, day INTEGER NOT NULL, topic TEXT NOT NULL, script_path TEXT NOT NULL,
 render_path TEXT, status TEXT NOT NULL DEFAULT 'draft', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS publications (
 id INTEGER PRIMARY KEY AUTOINCREMENT, draft_id TEXT NOT NULL UNIQUE, day INTEGER NOT NULL UNIQUE,
 platform TEXT NOT NULL, remote_id TEXT, permalink TEXT, published_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS events (
 id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL, detail TEXT NOT NULL,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_drafts_day ON drafts(day);
CREATE UNIQUE INDEX IF NOT EXISTS idx_one_publishing_per_day ON drafts(day) WHERE status='publishing';
"""
@contextmanager
def connect():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH, timeout=30)
    con.row_factory = sqlite3.Row
    try:
        con.execute("PRAGMA journal_mode=WAL")
        con.execute("PRAGMA foreign_keys=ON")
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()

def init_db():
    current_day=START_DAY
    try:
        state=json.loads(STATE_PATH.read_text(encoding="utf-8"))
        current_day=max(START_DAY,int(state.get("next_day",START_DAY)))
    except (OSError,ValueError,TypeError,json.JSONDecodeError):
        pass
    with connect() as c:
        c.executescript(SCHEMA)
        c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('next_day',?)", (str(current_day),))
        c.execute("UPDATE settings SET value=? WHERE key='next_day' AND CAST(value AS INTEGER) < ?",(str(current_day),current_day))
        c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('start_day',?)", (str(START_DAY),))
        c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('schema_version','1')")

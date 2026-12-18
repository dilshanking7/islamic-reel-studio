from __future__ import annotations
from .db import connect, init_db

def next_day() -> int:
    init_db()
    with connect() as c:
        row = c.execute("SELECT value FROM settings WHERE key='next_day'").fetchone()
        return int(row["value"])

def record_publication(draft_id: str, day: int, platform: str, remote_id: str = "", permalink: str = "") -> None:
    """Advance exactly once, and only for the current expected day."""
    init_db()
    with connect() as c:
        exists = c.execute("SELECT 1 FROM publications WHERE draft_id=? OR day=?", (draft_id, day)).fetchone()
        if exists:
            raise ValueError("This draft/day has already been recorded; refusing duplicate publication.")
        current = int(c.execute("SELECT value FROM settings WHERE key='next_day'").fetchone()["value"])
        if current != day:
            raise ValueError(f"Sequence conflict: expected Day {current}, got Day {day}.")
        c.execute("INSERT INTO publications(draft_id,day,platform,remote_id,permalink) VALUES(?,?,?,?,?)",
                  (draft_id, day, platform, remote_id, permalink))
        c.execute("UPDATE settings SET value=? WHERE key='next_day'", (str(day + 1),))
        c.execute("INSERT INTO events(kind,detail) VALUES('published',?)", (f"{platform}: day {day}, draft {draft_id}",))

def publication_history(limit: int = 100):
    init_db()
    with connect() as c:
        return [dict(r) for r in c.execute("SELECT * FROM publications ORDER BY day DESC LIMIT ?", (limit,))]

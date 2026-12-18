from __future__ import annotations
import json, os
from datetime import datetime, timezone
from .db import connect, init_db
from .config import STATE_PATH, START_DAY

def load_state() -> dict:
    try:
        state=json.loads(STATE_PATH.read_text(encoding="utf-8"))
        if isinstance(state,dict) and int(state.get("next_day",0))>=START_DAY:
            return state
    except (OSError,ValueError,TypeError,json.JSONDecodeError):
        pass
    return {"schema":1,"next_day":START_DAY,"pending":None,"last_publication":None}

def save_state(state: dict) -> None:
    STATE_PATH.parent.mkdir(parents=True,exist_ok=True)
    tmp=STATE_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    os.replace(tmp,STATE_PATH)

def next_day() -> int:
    state=load_state()
    if state.get("pending"):
        pending=state["pending"]
        raise RuntimeError(f"Day {pending.get('day')} is reserved for publication. Recover or unlock that run before generating another reel.")
    return int(state["next_day"])

def reserve_publication(draft_id: str, day: int, video_url: str, cloudinary_public_id: str = '') -> None:
    state=load_state()
    if state.get("pending"):
        raise RuntimeError(f"An unfinished Day {state['pending'].get('day')} publication already exists.")
    current=int(state["next_day"])
    if current != int(day):
        raise ValueError(f"Sequence conflict: expected Day {current}, got Day {day}.")
    state["pending"]={"draft_id":draft_id,"day":int(day),"video_url":video_url,
                      "reserved_at":datetime.now(timezone.utc).isoformat(),"cloudinary_public_id":cloudinary_public_id}
    save_state(state)

def clear_pending_after_verified_failure(draft_id: str, confirmed_not_published: bool=False) -> None:
    if not confirmed_not_published:
        raise PermissionError("Only unlock after verifying in Instagram that this reel was not published.")
    state=load_state()
    pending=state.get("pending") or {}
    if pending.get("draft_id") != draft_id:
        raise ValueError("Pending draft ID does not match.")
    state["pending"]=None
    save_state(state)

def record_publication(draft_id: str, day: int, platform: str, remote_id: str = "", permalink: str = "") -> None:
    """Advance once after remote publication has been verified."""
    init_db()
    state=load_state()
    pending=state.get("pending")
    if pending and (pending.get("draft_id") != draft_id or int(pending.get("day",-1)) != int(day)):
        raise ValueError("Publication does not match the reserved draft/day.")
    with connect() as c:
        exists=c.execute("SELECT 1 FROM publications WHERE draft_id=? OR day=?",(draft_id,day)).fetchone()
        if exists:
            raise ValueError("This draft/day has already been recorded; refusing duplicate publication.")
        current=int(c.execute("SELECT value FROM settings WHERE key='next_day'").fetchone()["value"])
        if current != int(day):
            raise ValueError(f"Sequence conflict: expected Day {current}, got Day {day}.")
        c.execute("INSERT INTO publications(draft_id,day,platform,remote_id,permalink) VALUES(?,?,?,?,?)",
                  (draft_id,day,platform,remote_id,permalink))
        c.execute("UPDATE settings SET value=? WHERE key='next_day'",(str(day+1),))
        c.execute("INSERT INTO events(kind,detail) VALUES('published',?)",(f"{platform}: day {day}, draft {draft_id}",))
    state["next_day"]=int(day)+1
    state["pending"]=None
    state["last_publication"]={"day":int(day),"platform":platform,"remote_id":remote_id,
                               "permalink":permalink,"published_at":datetime.now(timezone.utc).isoformat()}
    save_state(state)

def publication_history(limit: int = 100):
    init_db()
    with connect() as c:
        return [dict(r) for r in c.execute("SELECT * FROM publications ORDER BY day DESC LIMIT ?",(limit,))]

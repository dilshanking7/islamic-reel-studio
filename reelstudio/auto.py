from __future__ import annotations
import json, re, os
from pathlib import Path
from .config import DATA_DIR, DRAFT_DIR
from .db import init_db, connect
from .sequence import load_state, next_day, reserve_publication, record_publication, clear_pending_after_verified_failure
from .ai_script import generate
from .render import render
from .cleanup import cleanup_after_success, cleanup_stale_tmp
from .publisher import InstagramPublisher
from .cloudinary import upload_video, delete_video
from .audio import create_hindi_voiceover

TOPICS=[
    "Sabr aur mushkil waqt mein umeed",
    "Shukr aur rozmarra ki nematein",
    "Narmi se baat karna aur achha akhlaq",
    "Walidain ke saath izzat aur meharbani",
    "Padosiyon ke huqooq aur madad",
    "Sachchai aur amanatdari",
    "Gusse par qaboo aur sabr",
    "Zaruratmand ki madad aur sadaqah",
    "Waqt ki qadr aur achhe aamaal",
    "Maafi aur dil ki safai",
    "Safai aur zimmedari",
    "Ilm hasil karne ki ahmiyat",
    "Dusron ki izzat aur husn-e-akhlaq",
    "Umeed, dua aur tawakkul",
    "Chhoti nekiyon ki qadr",
    "Rishton mein rehmat aur narmi",
    "Zubaan ki hifazat aur sach bolna",
    "Hasad se bachna aur shukr",
    "Muskurahat aur logon ke saath achha sulook",
    "Rozana apne aamaal ka jaiza"
]

def _validate_generated(script: dict) -> None:
    text=" ".join([str(script.get("title","")),str(script.get("caption",""))]+[
        str(s.get("narration",""))+" "+str(s.get("title","")) for s in script.get("scenes",[])])
    if len(script.get("scenes",[]))<4: raise ValueError("Generated reel must have at least four scenes.")
    if re.search(r"(?i)(sahih\s+bukhari|sahih\s+muslim|qur.?an\s*\d+[:.]\d+|surah\s+\w+\s*\d+|hadith\s*(no\.?|number)?\s*\d+)",text):
        raise ValueError("Generated script contains a specific religious citation; automatic publishing stopped for manual verification.")

def _pending_file() -> Path:
    DATA_DIR.mkdir(parents=True,exist_ok=True)
    return DATA_DIR/"pending.json"

def recover_pending() -> bool:
    state=load_state(); pending=state.get("pending")
    if not pending: return False
    publisher=InstagramPublisher()
    remote=publisher.find_published_day(int(pending["day"]))
    if not remote: return False
    record_publication(pending["draft_id"],int(pending["day"]),"instagram",remote["id"],remote.get("permalink",""))
    try: delete_video(pending.get("cloudinary_public_id",""))
    except Exception as exc: print(f"WARNING: hosted video cleanup failed: {exc}")
    _pending_file().unlink(missing_ok=True)
    cleanup_after_success(str(pending["draft_id"]))
    return True

def prepare(publish: bool=False) -> dict:
    init_db()
    state=load_state()
    if state.get("pending"):
        if recover_pending():
            return {"recovered_previous_publication":True,"next_day":load_state()["next_day"]}
        p=state["pending"]
        raise RuntimeError(f"Day {p['day']} is still reserved. Instagram did not confirm it in the latest 50 posts. Verify the account before unlocking; no duplicate will be attempted.")
    day=next_day()
    topic=TOPICS[(day-44)%len(TOPICS)]
    script_path=DATA_DIR/"scripts"/f"day-{day}.json"
    script_path.parent.mkdir(parents=True,exist_ok=True)
    path,script=generate(topic,str(script_path))
    _validate_generated(script)
    for scene in script["scenes"]:
        spoken_words=len(str(scene.get("narration","")).split())
        scene["duration"]=max(float(scene.get("duration",6)),min(10.0,spoken_words/2.2+1.0))
    script["caption"]=(str(script.get("caption","")).strip()+"\n\n#IslamicReminder #IslamicReelStudio #IslamicReelStudioDay"+str(day)).strip()
    path.write_text(json.dumps(script,ensure_ascii=False,indent=2),encoding="utf-8")
    if os.getenv("GEMINI_IMAGE_MODEL","").strip() and os.getenv("GEMINI_API_KEY","").strip():
        try:
            from .visuals import generate_visuals
            script,_=generate_visuals(str(path),confirmed=True)
        except Exception as exc:
            print(f"WARNING: AI scene art unavailable; using local cinematic backgrounds: {exc}")
    elif os.getenv("PEXELS_API_KEY","").strip():
        try:
            from .visuals import fetch_pexels_visuals
            script,_=fetch_pexels_visuals(str(path))
        except Exception as exc:
            print(f"WARNING: Pexels visuals unavailable; using local cinematic backgrounds: {exc}")
    voice_path=DRAFT_DIR/script["id"]/"voiceover.mp3"
    script["voiceover"]=str(create_hindi_voiceover(script,voice_path))
    path.write_text(json.dumps(script,ensure_ascii=False,indent=2),encoding="utf-8")
    output=render(script)
    with connect() as c:
        c.execute("INSERT OR REPLACE INTO drafts(id,day,topic,script_path,render_path,status) VALUES(?,?,?,?,?,'ready')",
                  (script["id"],day,topic,str(path.resolve()),str(output.resolve())))
    result={"day":day,"draft_id":script["id"],"video":str(output),"topic":topic,"published":False}
    if not publish: return result
    uploaded=upload_video(output,f"day-{day}")
    reserve_publication(script["id"],day,uploaded["url"],uploaded["public_id"])
    _pending_file().write_text(json.dumps({"script":script,"video_url":uploaded["url"],"cloudinary_public_id":uploaded["public_id"]},ensure_ascii=False,indent=2),encoding="utf-8")
    result.update({"reserved":True})
    return result

def publish_pending() -> dict:
    state=load_state(); pending=state.get("pending")
    if not pending:
        return {"published":False,"message":"No reserved reel to publish (preview or already recovered)."}
    path=_pending_file()
    if not path.is_file():
        if recover_pending(): return {"published":False,"recovered":True,"next_day":load_state()["next_day"]}
        raise RuntimeError("Pending render data is missing. Verify Instagram before unlocking; automatic retry is blocked.")
    payload=json.loads(path.read_text(encoding="utf-8"))
    script=payload["script"]; video_url=payload["video_url"]
    if script.get("id")!=pending.get("draft_id") or int(script.get("day",-1))!=int(pending.get("day",-2)):
        raise RuntimeError("Pending script does not match the reserved sequence; refusing to publish.")
    remote=InstagramPublisher().publish_reel(script,video_url,approved=True)
    try: delete_video(payload.get("cloudinary_public_id") or pending.get("cloudinary_public_id",""))
    except Exception as exc: print(f"WARNING: hosted video cleanup failed: {exc}")
    cleanup_after_success(script["id"])
    cleanup_stale_tmp(0)
    Path(script.get("voiceover","")).unlink(missing_ok=True)
    path.unlink(missing_ok=True)
    Path(DATA_DIR/"scripts"/f"day-{script['day']}.json").unlink(missing_ok=True)
    return {"published":True,"day":script["day"],"permalink":remote.get("permalink"),"next_day":load_state()["next_day"]}

def unlock_pending(draft_id: str, confirmed: bool=False) -> None:
    state=load_state(); pending=state.get("pending") or {}
    if pending.get("draft_id") != draft_id: raise ValueError("Pending draft ID does not match.")
    clear_pending_after_verified_failure(draft_id,confirmed)
    try: delete_video(pending.get("cloudinary_public_id",""))
    except Exception as exc: print(f"WARNING: hosted video cleanup failed: {exc}")
    _pending_file().unlink(missing_ok=True)

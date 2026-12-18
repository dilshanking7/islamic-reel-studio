from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from .db import init_db, connect
from .sequence import next_day, publication_history
from .script import load_script, safe_id
from .render import render
from .publisher import InstagramPublisher
from .cleanup import cleanup_after_success, cleanup_stale_tmp
from .config import DRAFT_DIR

def _register(script, path, output):
    with connect() as c:
        c.execute("INSERT OR REPLACE INTO drafts(id,day,topic,script_path,render_path,status) VALUES(?,?,?,?,?,'ready')",
                  (script["id"],script["day"],script["topic"],str(Path(path).resolve()),str(output)))

def main():
    ap=argparse.ArgumentParser(prog="reelstudio")
    sub=ap.add_subparsers(dest="cmd",required=True)
    sub.add_parser("init"); sub.add_parser("next-day")
    r=sub.add_parser("render"); r.add_argument("script")
    p=sub.add_parser("publish"); p.add_argument("draft_id"); p.add_argument("--video-url",required=True); p.add_argument("--approve",action="store_true")
    h=sub.add_parser("history"); h.add_argument("--limit",type=int,default=100)
    sub.add_parser("cleanup")
    sv=sub.add_parser("serve"); sv.add_argument("--host",default="127.0.0.1"); sv.add_argument("--port",type=int,default=8765)
    gs=sub.add_parser("generate-script"); gs.add_argument("--topic",default=""); gs.add_argument("--output",default="")
    gv=sub.add_parser("generate-visuals"); gv.add_argument("script"); gv.add_argument("--confirm-ai",action="store_true")
    an=sub.add_parser("analytics"); an.add_argument("--limit",type=int,default=30)
    co=sub.add_parser("comments"); co.add_argument("media_id"); co.add_argument("--limit",type=int,default=30)
    rp=sub.add_parser("reply-comment"); rp.add_argument("comment_id"); rp.add_argument("message"); rp.add_argument("--approve",action="store_true")
    un=sub.add_parser("unlock-draft"); un.add_argument("draft_id"); un.add_argument("--confirm-not-published",action="store_true")
    aprep=sub.add_parser("auto-prepare"); aprep.add_argument("--publish",action="store_true")
    apub=sub.add_parser("auto-publish")
    aun=sub.add_parser("auto-unlock"); aun.add_argument("draft_id"); aun.add_argument("--confirm-not-published",action="store_true")
    args=ap.parse_args(); init_db()
    if args.cmd=="auto-prepare":
        from .auto import prepare
        print(json.dumps(prepare(args.publish),ensure_ascii=False,indent=2)); return 0
    if args.cmd=="auto-publish":
        from .auto import publish_pending
        print(json.dumps(publish_pending(),ensure_ascii=False,indent=2)); return 0
    if args.cmd=="auto-unlock":
        from .auto import unlock_pending
        unlock_pending(safe_id(args.draft_id),args.confirm_not_published); print("Pending publication unlocked."); return 0
    if args.cmd=="init":
        print("Initialized. Next sequence: Day",next_day()); return 0
    if args.cmd=="serve":
        from .web import serve
        serve(args.host,args.port); return 0
    if args.cmd=="next-day":
        print(next_day()); return 0
    if args.cmd=="history":
        print(json.dumps(publication_history(max(1,min(args.limit,500))),ensure_ascii=False,indent=2)); return 0
    if args.cmd=="cleanup":
        print("\\n".join(cleanup_stale_tmp()) or "No stale temp files."); return 0
    if args.cmd=="generate-script":
        from .ai_script import generate
        path,data=generate(args.topic,args.output)
        print(json.dumps({"script":str(path),"day":data["day"],"topic":data["topic"]},ensure_ascii=False)); return 0
    if args.cmd=="generate-visuals":
        from .visuals import generate_visuals
        script,images=generate_visuals(args.script,args.confirm_ai)
        print(json.dumps({"day":script["day"],"images":images},ensure_ascii=False)); return 0
    if args.cmd=="analytics":
        from .analytics import collect
        print(json.dumps(collect(args.limit),ensure_ascii=False,indent=2)); return 0
    if args.cmd=="comments":
        from .engagement import recent_comments
        print(json.dumps(recent_comments(args.media_id,args.limit),ensure_ascii=False,indent=2)); return 0
    if args.cmd=="unlock-draft":
        if not args.confirm_not_published: raise PermissionError("Only unlock after confirming Meta did not publish this draft.")
        with connect() as c: cur=c.execute("UPDATE drafts SET status=? WHERE id=? AND status=?",("ready",safe_id(args.draft_id),"publishing"))
        if cur.rowcount != 1: raise ValueError("No locked publishing draft found.")
        print("Draft unlocked for retry."); return 0
    if args.cmd=="reply-comment":
        from .engagement import reply_to_comment
        print(json.dumps(reply_to_comment(args.comment_id,args.message,args.approve),ensure_ascii=False,indent=2)); return 0
    if args.cmd=="render":
        script=load_script(args.script); output=render(script); _register(script,args.script,output)
        print(json.dumps({"id":script["id"],"day":script["day"],"video":str(output)},ensure_ascii=False)); return 0
    if args.cmd=="publish":
        if not args.approve: raise PermissionError("Pass --approve after reviewing the rendered reel.")
        draft_id=safe_id(args.draft_id)
        publisher=InstagramPublisher()
        if not args.video_url.startswith("https://"): raise ValueError("Meta requires a public HTTPS video URL.")
        with connect() as c:
            row=c.execute("SELECT * FROM drafts WHERE id=? AND status='ready'",(draft_id,)).fetchone()
            if not row: raise SystemExit("Ready draft not found.")
            script=json.loads(Path(row["script_path"]).read_text(encoding="utf-8"))
            current_day=int(c.execute("SELECT value FROM settings WHERE key='next_day'").fetchone()["value"])
            if int(script.get("day",-1)) != current_day:
                raise ValueError(f"Draft day is stale; current sequence is Day {current_day}.")
            try:
                cur=c.execute("UPDATE drafts SET status='publishing' WHERE id=? AND status='ready'",(draft_id,))
                if cur.rowcount != 1: raise RuntimeError("Draft was already claimed for publishing.")
            except Exception as exc:
                raise RuntimeError("Another draft may already be publishing for this day; check the local database.") from exc
        try:
            result=publisher.publish_reel(script,args.video_url,args.approve)
        except Exception as exc:
            raise RuntimeError(f"Publish outcome may need manual verification. Draft remains locked as 'publishing' to prevent duplicates: {exc}") from exc
        with connect() as c: c.execute("UPDATE drafts SET status='published' WHERE id=?",(draft_id,))
        removed=cleanup_after_success(draft_id)
        print(json.dumps({"published":result,"cleaned":removed},ensure_ascii=False,indent=2)); return 0
    return 1

if __name__=="__main__":
    try: raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {exc}",file=sys.stderr); raise SystemExit(1)

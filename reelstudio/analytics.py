from __future__ import annotations
import json, datetime
from pathlib import Path
from .config import DATA_DIR
from .db import connect, init_db
from .meta import MetaAPI

REEL_METRICS=("views","reach","likes","comments","saved","shares","total_interactions","ig_reels_avg_watch_time","ig_reels_video_view_total_time")
def collect(limit=30):
    """Read-only insights collector. Only metrics returned by Meta are stored; missing values stay missing."""
    init_db(); api=MetaAPI(); DATA_DIR.mkdir(parents=True,exist_ok=True)
    path=DATA_DIR/"analytics.json"
    try: store=json.loads(path.read_text(encoding="utf-8"))
    except Exception: store={"reels":{},"account":[]}
    store.setdefault("reels",{})
    with connect() as c:
        pubs=[dict(x) for x in c.execute("SELECT * FROM publications WHERE platform='instagram' ORDER BY day DESC LIMIT ?",(max(1,min(int(limit),100)),))]
    results=[]
    for pub in reversed(pubs):
        mid=pub.get("remote_id")
        if not mid: continue
        try:
            raw=api.get(f"{mid}/insights",{"metric":",".join(REEL_METRICS)})
            metrics={}
            for item in raw.get("data",[]):
                vals=item.get("values") or []
                value=vals[0].get("value") if vals else (item.get("total_value") or {}).get("value")
                if isinstance(value,(int,float)): metrics[item.get("name")]=value
            basic=api.get(mid,{"fields":"id,permalink,like_count,comments_count,timestamp"})
            snap={"date":datetime.datetime.now(datetime.timezone.utc).date().isoformat(),"metrics":metrics,
                  "permalink":basic.get("permalink"),"updated_at":datetime.datetime.now(datetime.timezone.utc).isoformat()}
            entry=store["reels"].setdefault(mid,{"snapshots":[]})
            if not entry["snapshots"] or entry["snapshots"][-1].get("date")!=snap["date"]: entry["snapshots"].append(snap)
            else: entry["snapshots"][-1]=snap
            entry["snapshots"]=entry["snapshots"][-90:]
            results.append({"day":pub["day"],"metrics":metrics,"permalink":snap["permalink"]})
        except Exception as exc:
            results.append({"day":pub["day"],"error":str(exc)[:240]})
    path.write_text(json.dumps(store,ensure_ascii=False,indent=2),encoding="utf-8")
    return results

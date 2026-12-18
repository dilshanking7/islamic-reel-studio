from __future__ import annotations
import json, datetime, os
from pathlib import Path
from .config import DATA_DIR
from .db import connect, init_db
from .meta import MetaAPI

REEL_METRICS=("views","reach","likes","comments","saved","shares","total_interactions","ig_reels_avg_watch_time","ig_reels_video_view_total_time")

def _metric_value(item):
    values=item.get("values") or []
    value=values[0].get("value") if values else (item.get("total_value") or {}).get("value")
    return value if isinstance(value,(int,float)) else None

def collect(limit=30):
    """Read-only insights collector with per-metric fallback for Meta API version differences."""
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
        metrics,missing={},{}
        try:
            raw=api.get(f"{mid}/insights",{"metric":",".join(REEL_METRICS)})
            for item in raw.get("data",[]):
                val=_metric_value(item)
                if val is not None: metrics[item.get("name")]=val
        except Exception as bulk_error:
            for metric in REEL_METRICS:
                try:
                    raw=api.get(f"{mid}/insights",{"metric":metric})
                    found=[x for x in raw.get("data",[]) if x.get("name")==metric]
                    val=_metric_value(found[0]) if found else None
                    if val is not None: metrics[metric]=val
                    else: missing[metric]="Meta did not return this metric."
                except Exception as exc:
                    missing[metric]=str(exc)[:180]
        basic={}
        try: basic=api.get(mid,{"fields":"id,permalink,like_count,comments_count,timestamp"})
        except Exception as exc: missing["basic_fields"]=str(exc)[:180]
        if not metrics:
            if isinstance(basic.get("like_count"),(int,float)): metrics["likes"]=basic["like_count"]
            if isinstance(basic.get("comments_count"),(int,float)): metrics["comments"]=basic["comments_count"]
        snap={"date":datetime.datetime.now(datetime.timezone.utc).date().isoformat(),"metrics":metrics,
              "missing":missing,"permalink":basic.get("permalink"),
              "updated_at":datetime.datetime.now(datetime.timezone.utc).isoformat()}
        entry=store["reels"].setdefault(mid,{"snapshots":[]})
        if not entry["snapshots"] or entry["snapshots"][-1].get("date")!=snap["date"]: entry["snapshots"].append(snap)
        else: entry["snapshots"][-1]=snap
        entry["snapshots"]=entry["snapshots"][-90:]
        results.append({"day":pub["day"],"metrics":metrics,"missing":missing,"permalink":snap["permalink"]})
    tmp=path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(store,ensure_ascii=False,indent=2),encoding="utf-8")
    os.replace(tmp,path)
    return results

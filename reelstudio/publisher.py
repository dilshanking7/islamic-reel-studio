from __future__ import annotations
import os, time, requests
from .sequence import record_publication

class InstagramPublisher:
    def __init__(self):
        self.token=(os.getenv("INSTAGRAM_ACCESS_TOKEN") or os.getenv("IG_ACCESS_TOKEN") or "").strip()
        self.user_id=(os.getenv("INSTAGRAM_USER_ID") or os.getenv("IG_USER_ID") or "").strip()
        self.version=os.getenv("META_API_VERSION","v25.0")
        if not self.token or not self.user_id:
            raise RuntimeError("Instagram credentials missing; set INSTAGRAM_ACCESS_TOKEN and INSTAGRAM_USER_ID.")
        self.base=f"https://graph.facebook.com/{self.version}/{self.user_id}"

    def publish_reel(self, draft: dict, video_url: str, approved: bool=False) -> dict:
        if not approved: raise PermissionError("Publishing requires explicit approval.")
        if not video_url.startswith("https://"): raise ValueError("Meta must be able to fetch an HTTPS video URL.")
        r=requests.post(self.base+"/media",data={"media_type":"REELS","video_url":video_url,
            "caption":draft.get("caption",""),"share_to_feed":"true","access_token":self.token},timeout=60)
        r.raise_for_status(); cid=r.json().get("id")
        if not cid: raise RuntimeError("Meta did not return a media container ID.")
        for _ in range(90):
            time.sleep(5)
            s=requests.get(f"https://graph.facebook.com/{self.version}/{cid}",
                params={"fields":"status_code,status","access_token":self.token},timeout=30)
            s.raise_for_status(); state=s.json().get("status_code")
            if state=="FINISHED": break
            if state in ("ERROR","EXPIRED"): raise RuntimeError(f"Meta media processing failed: {s.text[:300]}")
        else: raise TimeoutError("Meta media container did not finish within 7.5 minutes.")
        p=requests.post(self.base+"/media_publish",data={"creation_id":cid,"access_token":self.token},timeout=60)
        p.raise_for_status(); media_id=p.json().get("id")
        if not media_id: raise RuntimeError("Meta publish response missing media ID.")
        v=requests.get(f"https://graph.facebook.com/{self.version}/{media_id}",
            params={"fields":"id,permalink,media_type","access_token":self.token},timeout=30)
        v.raise_for_status(); remote=v.json()
        if remote.get("id") != media_id: raise RuntimeError("Could not verify published media.")
        record_publication(draft["id"],int(draft["day"]),"instagram",media_id,remote.get("permalink",""))
        return remote

    def find_published_day(self, day: int) -> dict | None:
        """Recover an interrupted workflow by finding its unique caption marker in recent public media."""
        marker=f"#IslamicReelStudioDay{int(day)}"
        r=requests.get(self.base+"/media",params={"fields":"id,caption,permalink,timestamp,media_type","limit":50,
            "access_token":self.token},timeout=45)
        r.raise_for_status()
        for item in r.json().get("data",[]):
            if marker in str(item.get("caption","")) and item.get("id"):
                return item
        return None

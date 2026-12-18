from __future__ import annotations
import os, requests
from urllib.parse import urljoin

class MetaAPI:
    def __init__(self):
        self.token=os.getenv("INSTAGRAM_ACCESS_TOKEN","").strip()
        self.version=os.getenv("META_API_VERSION","v25.0")
        if not self.token: raise RuntimeError("INSTAGRAM_ACCESS_TOKEN is not configured.")
        self.base=f"https://graph.facebook.com/{self.version}/"
    def get(self,path,params=None):
        q=dict(params or {}); q["access_token"]=self.token
        r=requests.get(urljoin(self.base,path.lstrip("/")),params=q,timeout=45)
        if not r.ok: raise RuntimeError(f"Meta API GET {path}: HTTP {r.status_code}: {r.text[:350]}")
        return r.json()
    def post(self,path,data=None):
        q=dict(data or {}); q["access_token"]=self.token
        r=requests.post(urljoin(self.base,path.lstrip("/")),data=q,timeout=45)
        if not r.ok: raise RuntimeError(f"Meta API POST {path}: HTTP {r.status_code}: {r.text[:350]}")
        return r.json()

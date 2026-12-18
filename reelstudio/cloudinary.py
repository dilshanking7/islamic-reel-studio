from __future__ import annotations
import hashlib, os, time, requests
from pathlib import Path

def _signature(params: dict, secret: str) -> str:
    base="&".join(f"{k}={params[k]}" for k in sorted(params) if k not in ("file","api_key","resource_type","cloud_name"))
    return hashlib.sha1((base+secret).encode("utf-8")).hexdigest()

def upload_video(path: str | Path, public_id: str) -> str:
    cloud=os.getenv("CLOUDINARY_CLOUD_NAME","").strip()
    key=os.getenv("CLOUDINARY_API_KEY","").strip()
    secret=os.getenv("CLOUDINARY_API_SECRET","").strip()
    if not all((cloud,key,secret)):
        raise RuntimeError("Set CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY and CLOUDINARY_API_SECRET repository secrets.")
    file=Path(path)
    if not file.is_file() or file.stat().st_size<1024: raise ValueError("Rendered MP4 is missing or empty.")
    params={"folder":"islamic-reel-studio","public_id":public_id,"timestamp":int(time.time())}
    signature=_signature(params,secret)
    url=f"https://api.cloudinary.com/v1_1/{cloud}/video/upload"
    with file.open("rb") as stream:
        response=requests.post(url,data={**params,"api_key":key,"signature":signature},
            files={"file":(file.name,stream,"video/mp4")},timeout=600)
    if not response.ok:
        raise RuntimeError(f"Cloudinary upload failed (HTTP {response.status_code}): {response.text[:300]}")
    result=response.json()
    secure_url=result.get("secure_url","")
    if not secure_url.startswith("https://"): raise RuntimeError("Cloudinary did not return a public HTTPS URL.")
    return secure_url

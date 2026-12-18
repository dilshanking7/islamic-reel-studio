from __future__ import annotations
import hashlib, os, time, requests
from pathlib import Path

def _signature(params: dict, secret: str) -> str:
    base="&".join(f"{k}={params[k]}" for k in sorted(params) if k not in ("file","api_key","signature"))
    return hashlib.sha1((base+secret).encode("utf-8")).hexdigest()

def _credentials():
    cloud=os.getenv("CLOUDINARY_CLOUD_NAME","").strip()
    key=os.getenv("CLOUDINARY_API_KEY","").strip()
    secret=os.getenv("CLOUDINARY_API_SECRET","").strip()
    if not all((cloud,key,secret)):
        raise RuntimeError("Set CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY and CLOUDINARY_API_SECRET repository secrets.")
    return cloud,key,secret

def upload_video(path: str | Path, public_id: str) -> dict:
    cloud,key,secret=_credentials()
    file=Path(path)
    if not file.is_file() or file.stat().st_size<1024: raise ValueError("Rendered MP4 is missing or empty.")
    params={"folder":"islamic-reel-studio","public_id":public_id,"timestamp":int(time.time()),"overwrite":"true"}
    signature=_signature(params,secret)
    url=f"https://api.cloudinary.com/v1_1/{cloud}/video/upload"
    with file.open("rb") as stream:
        response=requests.post(url,data={**params,"api_key":key,"signature":signature},
            files={"file":(file.name,stream,"video/mp4")},timeout=600)
    if not response.ok:
        raise RuntimeError(f"Cloudinary upload failed (HTTP {response.status_code}): {response.text[:300]}")
    result=response.json()
    secure_url=result.get("secure_url","")
    if not secure_url.startswith("https://") or not result.get("public_id"):
        raise RuntimeError("Cloudinary did not return a public HTTPS URL and public ID.")
    return {"url":secure_url,"public_id":result["public_id"]}

def delete_video(public_id: str) -> bool:
    if not public_id: return False
    cloud,key,secret=_credentials()
    params={"public_id":public_id,"timestamp":int(time.time()),"invalidate":"true"}
    signature=_signature(params,secret)
    response=requests.post(f"https://api.cloudinary.com/v1_1/{cloud}/video/destroy",
        data={**params,"api_key":key,"signature":signature},timeout=60)
    if not response.ok:
        raise RuntimeError(f"Cloudinary cleanup failed (HTTP {response.status_code}): {response.text[:250]}")
    return response.json().get("result") in ("ok","not found")

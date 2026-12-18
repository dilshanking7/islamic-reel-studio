from __future__ import annotations
import base64, json, os, re, requests
from pathlib import Path
from .script import load_script
from .config import DRAFT_DIR

def generate_visuals(script_path: str, confirmed: bool=False):
    if not confirmed:
        raise PermissionError("AI image generation may consume API quota or cost money. Re-run with --confirm-ai.")
    key=os.getenv("GEMINI_API_KEY","").strip()
    model=os.getenv("GEMINI_IMAGE_MODEL","").strip()
    if not key: raise RuntimeError("GEMINI_API_KEY is missing.")
    if not model: raise RuntimeError("Set GEMINI_IMAGE_MODEL to an image-generation model available to your Google AI project.")
    script=load_script(script_path)
    out_dir=DRAFT_DIR/script["id"]
    out_dir.mkdir(parents=True,exist_ok=True)
    made=[]
    for index,scene in enumerate(script["scenes"],1):
        if scene.get("image") and Path(scene["image"]).is_file():
            made.append(scene["image"]); continue
        prompt=f"""Create a premium cinematic 9:16 vertical background illustration for an educational Islamic reminder video.
Scene: {str(scene.get('visual',''))[:700]}
Narration context: {str(scene.get('narration',''))[:500]}
Visual direction: sophisticated film lighting, rich natural textures, layered depth, deliberate camera composition, atmospheric perspective, editorial color grading, elegant visual storytelling.
STRICT: no text, no letters, no subtitles, no logos, no watermark. Do not depict Prophets, Companions, revered religious figures, or identifiable real people. Prefer architecture, landscapes, geometric patterns, books, nature, objects and abstract symbolic visuals. No violence or sensational imagery.
"""
        url=f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        response=requests.post(url,headers={"x-goog-api-key":key,"Content-Type":"application/json"},
            json={"contents":[{"parts":[{"text":prompt}]}],"generationConfig":{"responseModalities":["TEXT","IMAGE"]}},timeout=180)
        if not response.ok: raise RuntimeError(f"Image generation failed for scene {index}: HTTP {response.status_code}: {response.text[:250]}")
        parts=response.json().get("candidates",[{}])[0].get("content",{}).get("parts",[])
        inline=next((p.get("inlineData") or p.get("inline_data") for p in parts if p.get("inlineData") or p.get("inline_data")),None)
        if not inline or not inline.get("data"): raise RuntimeError(f"Image model returned no image for scene {index}.")
        mime=inline.get("mimeType","image/png")
        ext=".jpg" if "jpeg" in mime else ".png"
        image_path=(out_dir/f"scene_{index:02d}{ext}").resolve()
        image_path.write_bytes(base64.b64decode(inline["data"]))
        scene["image"]=str(image_path)
        made.append(str(image_path))
    Path(script_path).write_text(json.dumps(script,ensure_ascii=False,indent=2),encoding="utf-8")
    return script,made

def fetch_pexels_visuals(script_path: str):
    """Fetch portrait stock backgrounds from Pexels; only use clearly non-human alt descriptions."""
    key=os.getenv("PEXELS_API_KEY","").strip()
    if not key: raise RuntimeError("PEXELS_API_KEY is missing.")
    script=load_script(script_path)
    out_dir=DRAFT_DIR/script["id"]; out_dir.mkdir(parents=True,exist_ok=True)
    blocked=re.compile(r"\\b(person|people|man|woman|child|children|face|portrait|crowd|boy|girl|human)\\b",re.I)
    headers={"Authorization":key}
    made=[]
    for index,scene in enumerate(script["scenes"],1):
        if scene.get("image") and Path(scene["image"]).is_file():
            made.append(scene["image"]); continue
        query=str(scene.get("visual","")).strip() or "cinematic architecture landscape geometric pattern"
        response=requests.get("https://api.pexels.com/v1/search",headers=headers,
            params={"query":query,"orientation":"portrait","size":"large","per_page":15},timeout=45)
        if not response.ok: raise RuntimeError(f"Pexels search failed HTTP {response.status_code}: {response.text[:180]}")
        photos=response.json().get("photos",[])
        chosen=next((p for p in photos if not blocked.search(str(p.get("alt",""))) and p.get("src",{}).get("large2x")),None)
        if not chosen:
            response=requests.get("https://api.pexels.com/v1/search",headers=headers,
                params={"query":"mosque architecture geometric islamic pattern landscape nature","orientation":"portrait","size":"large","per_page":15},timeout=45)
            response.raise_for_status()
            chosen=next((p for p in response.json().get("photos",[]) if not blocked.search(str(p.get("alt",""))) and p.get("src",{}).get("large2x")),None)
        if not chosen: continue
        image_response=requests.get(chosen["src"]["large2x"],timeout=90)
        image_response.raise_for_status()
        ext=".jpg"
        image_path=(out_dir/f"pexels_scene_{index:02d}{ext}").resolve()
        image_path.write_bytes(image_response.content)
        scene["image"]=str(image_path); made.append(str(image_path))
    Path(script_path).write_text(json.dumps(script,ensure_ascii=False,indent=2),encoding="utf-8")
    return script,made

from __future__ import annotations
import json, re, uuid
from pathlib import Path
from .sequence import next_day

def load_script(path: str | Path) -> dict:
    p = Path(path).resolve()
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("scenes"), list) or not data["scenes"]:
        raise ValueError("Script must be JSON with a non-empty scenes array.")
    for i, scene in enumerate(data["scenes"], 1):
        if not isinstance(scene, dict) or not str(scene.get("narration", "")).strip():
            raise ValueError(f"Scene {i} needs narration.")
        scene.setdefault("title", f"Scene {i}")
        scene.setdefault("visual", "Abstract cinematic background")
        scene.setdefault("duration", 5)
        scene["duration"] = max(3, min(12, float(scene["duration"])))
    data.setdefault("topic", p.stem)
    data.setdefault("day", next_day())
    if int(data["day"]) != next_day():
        raise ValueError(f"Script day must match next sequence day: {next_day()}")
    data.setdefault("id", f"day-{data['day']}-{uuid.uuid4().hex[:8]}")
    data.setdefault("language", "Hindi")
    data.setdefault("voiceover", "")
    data.setdefault("music", "")
    return data

def safe_id(value: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9_-]", "-", str(value))[:80].strip("-")
    if not value:
        raise ValueError("Invalid draft id")
    return value

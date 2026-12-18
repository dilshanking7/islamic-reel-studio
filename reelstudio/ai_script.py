from __future__ import annotations
import json, os, re, requests, uuid
from pathlib import Path
from .sequence import next_day

def generate(topic: str="", output: str=""):
    key=os.getenv("GEMINI_API_KEY","").strip()
    if not key: raise RuntimeError("Set GEMINI_API_KEY in .env to enable AI script writing.")
    model=os.getenv("GEMINI_MODEL","gemini-2.5-flash").strip()
    prompt=f"""Create a respectful, accurate Hindi/Hinglish Islamic educational vertical-reel script.
Topic requested: {topic or "Choose a useful beginner-friendly Islamic reminder"}.
Return ONLY JSON with keys topic,title,caption,source_note,scenes.
scenes must contain 4 to 6 objects with title, visual, narration, duration. Each narration should be about 8 to 12 spoken words so the Hindi voiceover fits the scene.
Narration must be natural spoken Hindi in Devanagari script, short and clear; use only a few common English words where natural.
Visual descriptions must use landscapes, architecture, geometric patterns, books, light, objects or abstract visuals only.
NEVER depict Prophets, Companions, revered religious figures, or imitate a real person's face/voice.
Never quote or paraphrase a specific Qur'an verse or hadith. Never invent religious rulings, references, narrator names, dates or authenticity grades. Use broad ethical reminders only; do not claim 'Allah said' or 'the Prophet said'.
Avoid precise religious claims entirely. Keep the message to broadly accepted values such as patience, gratitude, kindness and honesty.
Do not present a fatwa or claim scholarly authority. Avoid sectarian attacks, sensationalism and fabricated miracles.
Each scene duration 6 to 9 seconds. Use full-screen visual variety and meaningful visual direction.
"""
    url=f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    r=requests.post(url,headers={"x-goog-api-key":key,"Content-Type":"application/json"},
        json={"contents":[{"parts":[{"text":prompt}]}],"generationConfig":{"responseMimeType":"application/json","temperature":0.65}},timeout=120)
    if not r.ok: raise RuntimeError(f"Gemini request failed HTTP {r.status_code}: {r.text[:300]}")
    raw=r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    raw=re.sub(r"^\x60\x60\x60(?:json)?\s*|\s*\x60\x60\x60$","",raw)
    data=json.loads(raw)
    scenes=data.get("scenes")
    if not isinstance(scenes,list) or not 4<=len(scenes)<=6: raise ValueError("AI must return 4–6 scenes.")
    for i,s in enumerate(scenes,1):
        if not isinstance(s,dict) or not str(s.get("narration","")).strip(): raise ValueError(f"Scene {i} narration missing.")
        s["duration"]=max(4,min(8,float(s.get("duration",6))))
        s.setdefault("visual","Abstract geometric light and architecture")
    data["day"]=next_day()
    data["id"]=f"day-{data['day']}-ai-{uuid.uuid4().hex[:6]}"
    data["language"]="Hindi/Hinglish"
    data.setdefault("caption",data.get("title",""))
    data.setdefault("source_note","AI-generated draft. Verify every religious claim with reliable sources and a qualified scholar before publishing.")
    path=Path(output or f"examples/day{data['day']}.json")
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    return path,data

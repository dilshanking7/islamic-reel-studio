from __future__ import annotations
from pathlib import Path
from gtts import gTTS

def create_hindi_voiceover(script: dict, output: str | Path) -> Path:
    """Create a single Hindi voice track from the reviewed scene narration."""
    chunks=[]
    for scene in script.get("scenes",[]):
        text=str(scene.get("narration","")).strip()
        if text: chunks.append(text)
    if not chunks: raise ValueError("No narration available for voiceover.")
    # Keep the voice track concise; the renderer muxes it under the finished reel.
    spoken="। ".join(chunks)+"।"
    if len(spoken)>3500: raise ValueError("Narration is too long for one automatic voiceover.")
    target=Path(output); target.parent.mkdir(parents=True,exist_ok=True)
    gTTS(text=spoken,lang="hi",slow=False).save(str(target))
    if not target.is_file() or target.stat().st_size<1000:
        raise RuntimeError("Hindi text-to-speech did not produce a usable audio file.")
    return target

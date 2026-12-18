from __future__ import annotations
import json, math, shutil, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from .config import WIDTH, HEIGHT, FPS, CRF, PRESET, FFMPEG, FFPROBE, TMP_DIR, DRAFT_DIR
from .script import safe_id

def _font(size: int, bold: bool = False):
    candidates = [
        "C:/Windows/Fonts/mangal.ttf",\n        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf" if bold else "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",\n        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf"
    ]
    for f in candidates:
        try: return ImageFont.truetype(f, size)
        except OSError: pass
    return ImageFont.load_default()

def _wrap(draw, text, font, max_width):
    words, lines, line = str(text).split(), [], ""
    for word in words:
        test = (line + " " + word).strip()
        if draw.textbbox((0,0), test, font=font)[2] <= max_width: line = test
        else:
            if line: lines.append(line)
            line = word
    if line: lines.append(line)
    return lines

def _scene_image(scene: dict, index: int, total: int, out: Path):
    W,H=WIDTH,HEIGHT
    # Soft blurred image backdrop when a licensed/user-provided visual is supplied.
    src = Path(scene.get("image", "")).expanduser() if scene.get("image") else None
    if src and not src.is_absolute(): src = (Path.cwd()/src).resolve()
    if src and src.is_file():
        im=Image.open(src).convert("RGB")
        ratio=max(W/im.width,H/im.height); im=im.resize((int(im.width*ratio),int(im.height*ratio)))
        x=(im.width-W)//2; y=(im.height-H)//2; bg=im.crop((x,y,x+W,y+H)).filter(ImageFilter.GaussianBlur(22))
        fg=Image.open(src).convert("RGB"); r=min(W*.86/fg.width,H*.62/fg.height)
        fg=fg.resize((int(fg.width*r),int(fg.height*r)))
        bg.paste(fg,((W-fg.width)//2,(H-fg.height)//2))
    else:
        # Rich abstract gradient canvas, generated locally with no external asset.
        top=(13+index*9%24,20+index*7%28,45+index*11%50)
        bot=(6,10,24)
        bg=Image.new("RGB",(W,H))
        px=bg.load()
        for y in range(H):
            t=y/max(1,H-1)
            c=tuple(int(top[k]*(1-t)+bot[k]*t) for k in range(3))
            for x in range(W): px[x,y]=c
        glow=Image.new("RGBA",(W,H),(0,0,0,0)); gd=ImageDraw.Draw(glow)
        gd.ellipse((W*.18,H*.15,W*.9,H*.65),fill=(38,120,150,65))
        glow=glow.filter(ImageFilter.GaussianBlur(100)); bg=Image.alpha_composite(bg.convert("RGBA"),glow)
    if bg.mode != "RGBA": bg=bg.convert("RGBA")
    overlay=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(overlay)
    # Frame, progress line and hierarchy.
    d.rounded_rectangle((54,72,W-54,H-72),radius=34,outline=(255,255,255,42),width=2)
    d.rounded_rectangle((84,112,W-84,122),radius=5,fill=(255,255,255,55))
    d.rounded_rectangle((84,112,84+int((W-168)*(index+1)/total),122),radius=5,fill=(87,210,190,255))
    small=_font(34,True); title_font=_font(76,True); body_font=_font(45)
    d.text((90,165),"ISLAMIC REEL STUDIO",font=small,fill=(140,230,220,255))
    title=str(scene.get("title","")).strip()
    y=H*.29
    for line in _wrap(d,title,title_font,W-190)[:3]:
        d.text((90,y),line,font=title_font,fill=(255,255,255,255),stroke_width=1,stroke_fill=(0,0,0,80)); y+=98
    visual=str(scene.get("visual","")).strip()
    for line in _wrap(d,visual,_font(32),W-190)[:3]:
        d.text((92,y+25),line,font=_font(32),fill=(165,205,215,255)); y+=48
    # Subtle bottom caption band with narration; word-wrapped for phone-safe layout.
    narr=str(scene.get("narration","")).strip()
    band_y=int(H*.70)
    d.rounded_rectangle((72,band_y,W-72,H-190),radius=28,fill=(4,9,20,205),outline=(255,255,255,35),width=2)
    cy=band_y+42
    for line in _wrap(d,narr,body_font,W-210)[:6]:
        d.text((112,cy),line,font=body_font,fill=(245,247,250,255)); cy+=62
    d.text((90,H-145),f"SCENE {index+1:02d}  /  {total:02d}",font=small,fill=(180,195,210,255))
    bg=Image.alpha_composite(bg,overlay).convert("RGB")
    bg.save(out,quality=94)

def _probe(path: Path):
    p=subprocess.run([FFPROBE,"-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(path)],capture_output=True,text=True)
    if p.returncode: raise RuntimeError("ffprobe failed: "+p.stderr[-500:])
    return float(p.stdout.strip() or 0)

def render(script: dict) -> Path:
    draft_id=safe_id(script["id"])
    work=TMP_DIR/draft_id; final_dir=DRAFT_DIR/draft_id
    work.mkdir(parents=True,exist_ok=True); final_dir.mkdir(parents=True,exist_ok=True)
    clips=[]
    for i,scene in enumerate(script["scenes"]):
        img=work/f"scene_{i+1:02d}.jpg"; clip=work/f"scene_{i+1:02d}.mp4"
        _scene_image(scene,i,len(script["scenes"]),img)
        duration=float(scene["duration"])
        zoom=f"zoompan=z='min(zoom+0.0008,1.08)':d={int(duration*FPS)}:s={WIDTH}x{HEIGHT}:fps={FPS}"
        cmd=[FFMPEG,"-y","-loop","1","-i",str(img),"-t",str(duration),"-vf",zoom,"-r",str(FPS),"-an","-c:v","libx264","-pix_fmt","yuv420p","-preset",PRESET,"-crf",str(CRF),str(clip)]
        run=subprocess.run(cmd,capture_output=True,text=True)
        if run.returncode: raise RuntimeError("FFmpeg scene render failed: "+run.stderr[-1200:])
        clips.append(clip)
    silent=work/"silent.mp4"
    transition=0.45
    cmd=[FFMPEG,"-y"]
    for clip in clips: cmd += ["-i",str(clip)]
    if len(clips)==1:
        cmd += ["-map","0:v","-c:v","copy",str(silent)]
    else:
        filters=[]
        for i in range(len(clips)):
            filters.append(f"[{i}:v]settb=AVTB,setpts=PTS-STARTPTS,fps={FPS},format=yuv420p[v{i}]")
        current="v0"
        elapsed=0.0
        for i in range(1,len(clips)):
            elapsed += float(script["scenes"][i-1]["duration"])
            offset=max(0.0,elapsed-transition*i)
            out=f"x{i}"
            filters.append(f"[{current}][v{i}]xfade=transition=fade:duration={transition}:offset={offset:.3f}[{out}]")
            current=out
        cmd += ["-filter_complex",";".join(filters),"-map",f"[{current}]","-an","-c:v","libx264","-pix_fmt","yuv420p","-preset",PRESET,"-crf",str(CRF),str(silent)]
    run=subprocess.run(cmd,capture_output=True,text=True)
    if run.returncode: raise RuntimeError("FFmpeg scene transition failed: "+run.stderr[-1200:])
    output=final_dir/"reel.mp4"
    inputs=[FFMPEG,"-y","-i",str(silent)]
    voice=Path(script.get("voiceover","")).expanduser() if script.get("voiceover") else None
    music=Path(script.get("music","")).expanduser() if script.get("music") else None
    if voice and voice.is_file(): inputs += ["-i",str(voice)]
    if music and music.is_file(): inputs += ["-i",str(music)]
    if len(inputs)>4:
        filters=[]
        audio_idx=1
        if voice and voice.is_file():
            filters.append("[1:a]volume=1.0[voice]"); audio_idx=2
        if music and music.is_file():
            if voice and voice.is_file(): filters.append(f"[{audio_idx}:a]volume=0.14[music];[voice][music]amix=inputs=2:duration=first:dropout_transition=2[aout]")
            else: filters.append("[1:a]volume=0.14[aout]")
        if voice and voice.is_file() and music and music.is_file(): inputs += ["-filter_complex",";".join(filters),"-map","0:v","-map","[aout]"]
        elif voice and voice.is_file(): inputs += ["-map","0:v","-map","1:a"]
        elif music and music.is_file(): inputs += ["-map","0:v","-map","1:a"]
        inputs += ["-c:v","copy","-c:a","aac","-shortest"]
    else: inputs += ["-c","copy"]
    inputs += [str(output)]
    run=subprocess.run(inputs,capture_output=True,text=True)
    if run.returncode: raise RuntimeError("Final mux failed: "+run.stderr[-1200:])
    if _probe(output)<1: raise RuntimeError("Rendered video is empty.")
    (final_dir/"script.json").write_text(json.dumps(script,ensure_ascii=False,indent=2),encoding="utf-8")
    return output

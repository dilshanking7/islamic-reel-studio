from __future__ import annotations
import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

def path_env(name: str, default: str) -> Path:
    p = Path(os.getenv(name, default)).expanduser()
    return p if p.is_absolute() else (ROOT / p).resolve()

DATA_DIR = path_env("STUDIO_DATA_DIR", "data")
DB_PATH = DATA_DIR / "studio.sqlite3"\nSTATE_PATH = ROOT / "state" / "sequence.json"
RENDER_DIR = ROOT / "renders"
TMP_DIR = RENDER_DIR / "tmp"
DRAFT_DIR = RENDER_DIR / "drafts"
UPLOAD_DIR = ROOT / "uploads"
ASSET_DIR = ROOT / "assets"
WIDTH = int(os.getenv("VIDEO_WIDTH", "1080"))
HEIGHT = int(os.getenv("VIDEO_HEIGHT", "1920"))
FPS = int(os.getenv("VIDEO_FPS", "30"))
CRF = int(os.getenv("VIDEO_CRF", "20"))
PRESET = os.getenv("VIDEO_PRESET", "medium")
FFMPEG = os.getenv("FFMPEG_BIN", "ffmpeg")
FFPROBE = os.getenv("FFPROBE_BIN", "ffprobe")
START_DAY = int(os.getenv("STUDIO_START_DAY", "44"))

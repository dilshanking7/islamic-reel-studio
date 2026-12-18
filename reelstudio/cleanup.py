from __future__ import annotations
from pathlib import Path
import shutil
from .config import TMP_DIR, DRAFT_DIR

def _safe_child(root: Path, target: Path) -> bool:
    root = root.resolve()
    target = target.resolve()
    return target != root and root in target.parents

def cleanup_after_success(draft_id: str) -> list[str]:
    """Delete only generated temporary output for a confirmed published draft."""
    removed = []
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    draft_render = DRAFT_DIR / draft_id
    for target in (draft_render,):
        if _safe_child(DRAFT_DIR, target) and target.exists() and target.is_dir() and not target.is_symlink():
            shutil.rmtree(target)
            removed.append(str(target))
    # Shared temp folder is not cleared wholesale: another render may be active.
    return removed

def cleanup_stale_tmp(max_age_hours: int = 24) -> list[str]:
    import time
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    cutoff = time.time() - max_age_hours * 3600
    removed = []
    for p in TMP_DIR.iterdir():
        if p.is_symlink() or not p.is_file():
            continue
        if p.stat().st_mtime < cutoff and _safe_child(TMP_DIR, p):
            p.unlink()
            removed.append(str(p))
    return removed

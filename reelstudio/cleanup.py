from __future__ import annotations
from pathlib import Path
import shutil, time
from .config import TMP_DIR, DRAFT_DIR

def _safe_child(root: Path, target: Path) -> bool:
    root = root.resolve()
    target = target.resolve()
    return target != root and root in target.parents

def cleanup_after_success(draft_id: str) -> list[str]:
    """Remove generated draft/temp files only after a verified publication."""
    removed = []
    for root in (DRAFT_DIR, TMP_DIR):
        root.mkdir(parents=True, exist_ok=True)
        target = root / draft_id
        if _safe_child(root, target) and target.exists() and target.is_dir() and not target.is_symlink():
            shutil.rmtree(target)
            removed.append(str(target))
    return removed

def cleanup_stale_tmp(max_age_hours: int = 24) -> list[str]:
    """Remove old files/directories under the dedicated generated-temp root only."""
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    cutoff = time.time() - max(1, int(max_age_hours)) * 3600
    removed = []
    for target in TMP_DIR.iterdir():
        if target.is_symlink() or not _safe_child(TMP_DIR, target):
            continue
        try:
            if target.stat().st_mtime >= cutoff:
                continue
            if target.is_dir():
                shutil.rmtree(target)
            elif target.is_file():
                target.unlink()
            else:
                continue
            removed.append(str(target))
        except FileNotFoundError:
            continue
    return removed

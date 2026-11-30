from pathlib import Path
from uuid import uuid4
from app.core.config import settings

def media_root() -> Path:
    root = Path(settings.media_storage_path).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root

def new_storage_path(kind: str, suffix: str) -> tuple[str, Path]:
    safe_suffix = suffix.lower() if suffix.lower() in {".wav", ".flac", ".mp3", ".m4a", ".jpg"} else ".bin"
    key = f"{kind}/{uuid4().hex}{safe_suffix}"
    path = (media_root() / key).resolve()
    if media_root() not in path.parents:
        raise ValueError("Invalid storage path")
    path.parent.mkdir(parents=True, exist_ok=True)
    return key, path

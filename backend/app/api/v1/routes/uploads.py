import hashlib
import os
import tempfile
from pathlib import Path
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status\nfrom fastapi.responses import FileResponse
from mutagen import File as MutagenFile
from PIL import Image, UnidentifiedImageError
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core.config import settings
from app.database.session import get_db
from app.models.artist import Artist
from app.models.song import Song
from app.models.song_asset import SongAsset
from app.models.user import User
from app.services.media_storage import new_storage_path

router = APIRouter()
CHUNK_SIZE = 1024 * 1024
AUDIO_TYPES = {
    ".wav": ("audio/wav", lambda h: h[:4] == b"RIFF" and h[8:12] == b"WAVE"),
    ".flac": ("audio/flac", lambda h: h[:4] == b"fLaC"),
    ".mp3": ("audio/mpeg", lambda h: h[:3] == b"ID3" or (len(h) > 1 and h[0] == 0xFF and (h[1] & 0xE0) == 0xE0)),
    ".m4a": ("audio/mp4", lambda h: len(h) >= 12 and h[4:8] == b"ftyp"),
}

def owned_song(db: Session, song_id: int, user: User) -> Song:
    song = db.scalar(select(Song).join(Artist).where(Song.id == song_id, Artist.user_id == user.id))
    if not song:
        raise HTTPException(status_code=404, detail="Şarkı bulunamadı veya bu işlem için yetkiniz yok.")
    return song

async def save_upload_stream(upload: UploadFile, destination: Path, max_bytes: int) -> tuple[int, str, bytes]:
    total = 0
    digest = hashlib.sha256()
    header = b""
    try:
        with destination.open("wb") as target:
            while chunk := await upload.read(CHUNK_SIZE):
                total += len(chunk)
                if total > max_bytes:
                    raise HTTPException(status_code=413, detail="Dosya izin verilen boyutu aşıyor.")
                if len(header) < 32:
                    header += chunk[:32-len(header)]
                digest.update(chunk)
                target.write(chunk)
        if total == 0:
            raise HTTPException(status_code=400, detail="Boş dosya yüklenemez.")
        return total, digest.hexdigest(), header
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    finally:
        await upload.close()

def replace_asset(db: Session, song_id: int, kind: str, record: SongAsset):
    previous = db.scalar(select(SongAsset).where(SongAsset.song_id == song_id, SongAsset.kind == kind))
    previous_key = previous.storage_key if previous else None
    try:
        if previous:
            db.delete(previous)
            db.flush()
        db.add(record)
        db.commit()
        db.refresh(record)
    except Exception:
        db.rollback()
        raise
    if previous_key:
        (Path(settings.media_storage_path).resolve() / previous_key).unlink(missing_ok=True)


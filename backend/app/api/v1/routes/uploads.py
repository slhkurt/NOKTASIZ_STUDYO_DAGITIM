import hashlib
import os
import tempfile
from pathlib import Path
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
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
    ".wav": ("audio/wav", lambda h: len(h) >= 12 and h[:4] == b"RIFF" and h[8:12] == b"WAVE"),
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

def replace_asset(db: Session, kind: str, record: SongAsset):
    previous = db.scalar(select(SongAsset).where(SongAsset.song_id == record.song_id, SongAsset.kind == kind))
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

@router.post("/audio", status_code=status.HTTP_201_CREATED)
async def upload_audio(song_id: int = Form(...), file: UploadFile = File(...), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    song = owned_song(db, song_id, user)
    extension = Path(file.filename or "").suffix.lower()
    if extension not in AUDIO_TYPES:
        raise HTTPException(status_code=415, detail="Yalnızca WAV, FLAC, MP3 ve M4A dosyaları kabul edilir.")
    key, destination = new_storage_path("audio", extension)
    try:
        size, digest, header = await save_upload_stream(file, destination, settings.max_audio_upload_bytes)
        mime_type, signature_check = AUDIO_TYPES[extension]
        if not signature_check(header):
            raise HTTPException(status_code=415, detail="Dosya içeriği seçilen ses formatıyla eşleşmiyor.")
        try:
            media = MutagenFile(str(destination))
            if media is None or not getattr(media, "info", None):
                raise ValueError("Unsupported audio metadata")
            info = media.info
            duration = int(info.length) if getattr(info, "length", None) else None
            bitrate = int(info.bitrate) if getattr(info, "bitrate", None) else None
            sample_rate = int(info.sample_rate) if getattr(info, "sample_rate", None) else None
            channels = int(info.channels) if getattr(info, "channels", None) else None
        except Exception as exc:
            raise HTTPException(status_code=422, detail="Ses dosyasının metadata bilgileri okunamadı veya dosya bozuk.") from exc
        asset = SongAsset(song_id=song.id, kind="audio", original_filename=(file.filename or "audio")[:255], storage_key=key, mime_type=mime_type, size_bytes=size, sha256=digest, duration_seconds=duration, bitrate=bitrate, sample_rate=sample_rate, channels=channels)
        replace_asset(db, "audio", asset)
        return {"id": asset.id, "song_id": song.id, "kind": asset.kind, "filename": asset.original_filename, "size_bytes": size, "sha256": digest, "duration_seconds": duration, "bitrate": bitrate, "sample_rate": sample_rate, "channels": channels, "storage_status": "stored"}
    except Exception:
        destination.unlink(missing_ok=True)
        raise

@router.post("/cover", status_code=status.HTTP_201_CREATED)
async def upload_cover(song_id: int = Form(...), file: UploadFile = File(...), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    song = owned_song(db, song_id, user)
    extension = Path(file.filename or "").suffix.lower()
    if extension not in {".jpg", ".jpeg", ".png"}:
        raise HTTPException(status_code=415, detail="Kapak için JPG, JPEG veya PNG dosyası yükleyin.")
    fd, temporary_name = tempfile.mkstemp(prefix="noktasiz-cover-")
    os.close(fd)
    temporary = Path(temporary_name)
    destination = None
    try:
        size, _raw_digest, _header = await save_upload_stream(file, temporary, settings.max_cover_upload_bytes)
        try:
            with Image.open(temporary) as image:
                image.verify()
            with Image.open(temporary) as image:
                width, height = image.size
                if width != height:
                    raise HTTPException(status_code=422, detail="Kapak görseli kare formatta olmalıdır.")
                if width < settings.min_cover_dimension:
                    raise HTTPException(status_code=422, detail=f"Kapak çözünürlüğü en az {settings.min_cover_dimension} × {settings.min_cover_dimension} piksel olmalıdır.")
                image = image.convert("RGB")
                key, destination = new_storage_path("covers", ".jpg")
                image.save(destination, format="JPEG", quality=95, optimize=True)
        except HTTPException:
            raise
        except (UnidentifiedImageError, OSError, ValueError) as exc:
            raise HTTPException(status_code=415, detail="Görsel okunamadı veya desteklenmeyen bir dosya.") from exc
        digest = hashlib.sha256(destination.read_bytes()).hexdigest()
        final_size = destination.stat().st_size
        asset = SongAsset(song_id=song.id, kind="cover", original_filename=(file.filename or "cover")[:255], storage_key=key, mime_type="image/jpeg", size_bytes=final_size, sha256=digest, width=width, height=height)
        replace_asset(db, "cover", asset)
        return {"id": asset.id, "song_id": song.id, "kind": asset.kind, "filename": asset.original_filename, "size_bytes": final_size, "sha256": digest, "width": width, "height": height, "format": "JPEG", "source_size_bytes": size, "storage_status": "stored"}
    except Exception:
        if destination:
            destination.unlink(missing_ok=True)
        raise
    finally:
        temporary.unlink(missing_ok=True)

@router.get("/songs/{song_id}/assets")
def list_song_assets(song_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    owned_song(db, song_id, user)
    assets = db.scalars(select(SongAsset).where(SongAsset.song_id == song_id).order_by(SongAsset.kind))
    return [{"id": item.id, "kind": item.kind, "filename": item.original_filename, "mime_type": item.mime_type, "size_bytes": item.size_bytes, "sha256": item.sha256, "duration_seconds": item.duration_seconds, "bitrate": item.bitrate, "sample_rate": item.sample_rate, "channels": item.channels, "width": item.width, "height": item.height, "download_url": f"/api/v1/uploads/assets/{item.id}/file"} for item in assets]

@router.get("/assets/{asset_id}/file")
def download_song_asset(asset_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    asset = db.scalar(select(SongAsset).join(Song, SongAsset.song_id == Song.id).join(Artist, Song.artist_id == Artist.id).where(SongAsset.id == asset_id, Artist.user_id == user.id))
    if not asset:
        raise HTTPException(status_code=404, detail="Dosya bulunamadı.")
    root = Path(settings.media_storage_path).resolve()
    path = (root / asset.storage_key).resolve()
    if root not in path.parents or not path.is_file():
        raise HTTPException(status_code=404, detail="Depolanan dosya bulunamadı.")
    return FileResponse(path, media_type=asset.mime_type, filename=asset.original_filename)

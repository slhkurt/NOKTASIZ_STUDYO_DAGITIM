import re
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.album import Album
from app.models.artist import Artist
from app.models.catalog_identifier import CatalogIdentifier
from app.models.song import Song
from app.models.user import User

router = APIRouter()
ALLOWED_SOURCES = {"artist", "label", "agency", "existing_catalog"}


class IdentifierClaim(BaseModel):
    value: str = Field(min_length=12, max_length=13)
    source: str = Field(pattern=r"^(artist|label|agency|existing_catalog)$")


def valid_isrc(value: str) -> bool:
    return bool(re.fullmatch(r"[A-Z]{2}[A-Z0-9]{3}[0-9]{7}", value))


def valid_upc_ean(value: str) -> bool:
    if not re.fullmatch(r"(?:[0-9]{12}|[0-9]{13})", value):
        return False
    digits = [int(char) for char in value]
    check = digits[-1]
    body = digits[:-1]
    weighted_sum = sum(digit * (3 if (len(body) - index) % 2 == 1 else 1) for index, digit in enumerate(body))
    return (10 - weighted_sum % 10) % 10 == check


def _record(db: Session, *, kind: str, value: str, source: str, user: User, song_id=None, album_id=None):
    record = CatalogIdentifier(
        identifier_type=kind, value=value, source=source,
        verification_status="provided_unverified", assigned_by=user.id,
        song_id=song_id, album_id=album_id,
    )
    db.add(record)


@router.post("/songs/{song_id}/isrc", status_code=status.HTTP_201_CREATED)
def register_song_isrc(song_id: int, payload: IdentifierClaim, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    value = payload.value.strip().upper()
    if not valid_isrc(value):
        raise HTTPException(status_code=422, detail="ISRC biçimi geçersiz. Beklenen biçim: 2 ülke harfi + 3 kayıtçı karakteri + 7 rakam.")
    song = db.scalar(select(Song).join(Artist).where(Song.id == song_id, Artist.user_id == user.id))
    if song is None:
        raise HTTPException(status_code=404, detail="Şarkı bulunamadı.")
    if song.isrc and song.isrc != value:
        raise HTTPException(status_code=409, detail="Şarkıda farklı bir ISRC kayıtlı. Önce mevcut kayıt incelenmeli.")
    _record(db, kind="ISRC", value=value, source=payload.source, user=user, song_id=song.id)
    song.isrc = value
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Bu ISRC başka bir katalog kaydında zaten kullanılıyor.")
    return {"identifier_type": "ISRC", "value": value, "source": payload.source, "verification_status": "provided_unverified", "message": "Kod biçim kontrolünden geçti; tahsis sahibi harici kaynaktan doğrulanmadı."}


@router.post("/albums/{album_id}/upc", status_code=status.HTTP_201_CREATED)
def register_album_upc(album_id: int, payload: IdentifierClaim, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    value = payload.value.strip()
    if not valid_upc_ean(value):
        raise HTTPException(status_code=422, detail="UPC/EAN kontrol basamağı geçersiz.")
    album = db.scalar(select(Album).join(Artist, Album.artist_id == Artist.id).where(Album.id == album_id, Artist.user_id == user.id))
    if album is None:
        raise HTTPException(status_code=404, detail="Albüm bulunamadı.")
    if album.upc and album.upc != value:
        raise HTTPException(status_code=409, detail="Albümde farklı bir UPC/EAN kayıtlı. Önce mevcut kayıt incelenmeli.")
    _record(db, kind="UPC", value=value, source=payload.source, user=user, album_id=album.id)
    album.upc = value
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Bu UPC/EAN başka bir katalog kaydında zaten kullanılıyor.")
    return {"identifier_type": "UPC", "value": value, "source": payload.source, "verification_status": "provided_unverified", "message": "Kontrol basamağı doğrulandı; kodun tahsis sahibi harici kaynaktan doğrulanmadı."}


@router.get("/songs/{song_id}")
def list_song_identifiers(song_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    song = db.scalar(select(Song).join(Artist).where(Song.id == song_id, Artist.user_id == user.id))
    if song is None:
        raise HTTPException(status_code=404, detail="Şarkı bulunamadı.")
    records = db.scalars(select(CatalogIdentifier).where(CatalogIdentifier.song_id == song.id).order_by(CatalogIdentifier.created_at.desc())).all()
    return [{"identifier_type": row.identifier_type, "value": row.value, "source": row.source, "verification_status": row.verification_status, "created_at": row.created_at} for row in records]


@router.get("/albums/{album_id}")
def list_album_identifiers(album_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    album = db.scalar(select(Album).join(Artist, Album.artist_id == Artist.id).where(Album.id == album_id, Artist.user_id == user.id))
    if album is None:
        raise HTTPException(status_code=404, detail="Albüm bulunamadı.")
    records = db.scalars(select(CatalogIdentifier).where(CatalogIdentifier.album_id == album.id).order_by(CatalogIdentifier.created_at.desc())).all()
    return [{"identifier_type": row.identifier_type, "value": row.value, "source": row.source, "verification_status": row.verification_status, "created_at": row.created_at} for row in records]

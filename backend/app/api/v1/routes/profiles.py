from datetime import datetime, timezone
from urllib.parse import urlparse
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.artist import Artist
from app.models.artist_profile_verification import ArtistProfileVerification
from app.models.platform import Platform
from app.models.platform_artist_profile import PlatformArtistProfile
from app.models.user import User
from app.schemas.profile import ArtistProfileCreate, ArtistProfileUpdate, VerificationCreate

router = APIRouter()
ALLOWED_HOSTS = {
    "spotify": ("spotify.com",),
    "apple_music": ("music.apple.com", "itunes.apple.com"),
    "youtube_music": ("youtube.com",),
    "tiktok": ("tiktok.com",),
    "meta": ("instagram.com", "facebook.com"),
}

def owned_profile(db: Session, profile_id: int, user: User):
    profile = db.scalar(select(PlatformArtistProfile).join(Artist, PlatformArtistProfile.artist_id == Artist.id).where(PlatformArtistProfile.id == profile_id, Artist.user_id == user.id))
    if not profile:
        raise HTTPException(status_code=404, detail="Sanatçı platform profili bulunamadı.")
    return profile

def validate_platform_url(platform_code: str, url: str):
    host = (urlparse(str(url)).hostname or "").lower()
    allowed = ALLOWED_HOSTS.get(platform_code, ())
    if not any(host == domain or host.endswith("." + domain) for domain in allowed):
        raise HTTPException(status_code=422, detail="Profil bağlantısı seçilen platformun resmi alan adıyla eşleşmiyor.")

def serialize_profile(db: Session, profile: PlatformArtistProfile):
    platform = db.get(Platform, profile.platform_id)
    return {
        "id": profile.id, "artist_id": profile.artist_id, "platform_id": profile.platform_id,
        "profile_url": profile.profile_url, "platform_artist_id": profile.platform_artist_id,
        "verification_status": profile.verification_status, "last_updated": profile.last_updated,
        "created_at": profile.created_at, "platform_code": platform.code, "platform_name": platform.name
    }

@router.get("")
def list_artist_profiles(artist_id: int | None = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    query = select(PlatformArtistProfile).join(Artist).where(Artist.user_id == user.id)
    if artist_id is not None:
        query = query.where(PlatformArtistProfile.artist_id == artist_id)
    profiles = db.scalars(query.order_by(PlatformArtistProfile.created_at.desc())).all()
    return [serialize_profile(db, profile) for profile in profiles]

@router.post("", status_code=status.HTTP_201_CREATED)
def create_artist_profile(payload: ArtistProfileCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    artist = db.scalar(select(Artist).where(Artist.id == payload.artist_id, Artist.user_id == user.id))
    if not artist:
        raise HTTPException(status_code=404, detail="Sanatçı profili bulunamadı.")
    platform_code = payload.platform_code.strip().lower()
    platform = db.scalar(select(Platform).where(Platform.code == platform_code, Platform.enabled.is_(True)))
    if not platform:
        raise HTTPException(status_code=404, detail="Platform bulunamadı.")
    validate_platform_url(platform_code, str(payload.profile_url))
    existing = db.scalar(select(PlatformArtistProfile).where(PlatformArtistProfile.artist_id == artist.id, PlatformArtistProfile.platform_id == platform.id))
    if existing:
        raise HTTPException(status_code=409, detail="Bu sanatçı için platform profili zaten kayıtlı.")
    profile = PlatformArtistProfile(artist_id=artist.id, platform_id=platform.id, profile_url=str(payload.profile_url), platform_artist_id=payload.platform_artist_id, verification_status="unverified", last_updated=datetime.now(timezone.utc))
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return serialize_profile(db, profile)

@router.patch("/{profile_id}")
def update_artist_profile(profile_id: int, payload: ArtistProfileUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    profile = owned_profile(db, profile_id, user)
    platform = db.get(Platform, profile.platform_id)
    changes = payload.model_dump(exclude_unset=True)
    if "profile_url" in changes and changes["profile_url"] is not None:
        validate_platform_url(platform.code, str(changes["profile_url"]))
        profile.profile_url = str(changes["profile_url"])\n        profile.verification_status = "unverified"
    if "platform_artist_id" in changes:
        profile.platform_artist_id = changes["platform_artist_id"]
    profile.last_updated = datetime.now(timezone.utc)
    db.commit()
    db.refresh(profile)
    return serialize_profile(db, profile)

@router.post("/{profile_id}/verification", status_code=status.HTTP_201_CREATED)
def request_profile_verification(profile_id: int, payload: VerificationCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    profile = owned_profile(db, profile_id, user)
    record = ArtistProfileVerification(profile_id=profile.id, status="manual_pending", request_reference=payload.official_process_reference, notes=payload.notes)
    profile.verification_status = "manual_pending"
    db.add(record)
    db.commit()
    db.refresh(record)
    return {
        "verification": {"id": record.id, "profile_id": record.profile_id, "status": record.status, "requested_at": record.requested_at},
        "message": "Doğrulama talebi yalnızca uygulamada takip kaydına alındı. Platformun resmi sanatçı doğrulama sürecini ayrıca tamamlamalısınız; platforma otomatik başvuru yapılmadı."
    }

@router.get("/{profile_id}/verifications")
def list_profile_verifications(profile_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    profile = owned_profile(db, profile_id, user)
    records = db.scalars(select(ArtistProfileVerification).where(ArtistProfileVerification.profile_id == profile.id).order_by(ArtistProfileVerification.requested_at.desc())).all()
    return [{"id": item.id, "status": item.status, "request_reference": item.request_reference, "notes": item.notes, "requested_at": item.requested_at, "reviewed_at": item.reviewed_at} for item in records]


@router.delete("/{profile_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_artist_profile(profile_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    profile = owned_profile(db, profile_id, user)
    db.delete(profile)
    db.commit()

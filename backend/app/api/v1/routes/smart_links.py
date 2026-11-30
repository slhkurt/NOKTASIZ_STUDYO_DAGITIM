import io
import re
import secrets
import unicodedata
from urllib.parse import urlparse
import qrcode
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse, StreamingResponse
from sqlalchemy import select, update
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core.config import settings
from app.database.session import get_db
from app.models.artist import Artist
from app.models.platform import Platform
from app.models.smart_link import SmartLink
from app.models.smart_link_click import SmartLinkClick
from app.models.smart_link_destination import SmartLinkDestination
from app.models.song import Song
from app.models.user import User
from app.schemas.smart_link import SmartLinkCreate

router = APIRouter()
ALLOWED_HOSTS = {
    "spotify": ("spotify.com",),
    "apple_music": ("music.apple.com", "itunes.apple.com"),
    "youtube_music": ("youtube.com",),
    "tiktok": ("tiktok.com",),
    "meta": ("instagram.com", "facebook.com"),
}

def validate_destination(code: str, url: str):
    parsed = urlparse(str(url))
    host = (parsed.hostname or "").lower()
    allowed = ALLOWED_HOSTS.get(code, ())
    if parsed.scheme != "https" or not any(host == domain or host.endswith("." + domain) for domain in allowed):
        raise HTTPException(status_code=422, detail=f"{code} için resmi HTTPS platform bağlantısı gerekli.")

def owned_link(db: Session, link_id: int, user: User):
    link = db.scalar(select(SmartLink).where(SmartLink.id == link_id, SmartLink.user_id == user.id))
    if not link:
        raise HTTPException(status_code=404, detail="Smart Link bulunamadı.")
    return link

def serialize_link(db: Session, link: SmartLink):
    destinations = db.scalars(select(SmartLinkDestination).where(SmartLinkDestination.smart_link_id == link.id)).all()
    output = []
    for destination in destinations:
        platform = db.get(Platform, destination.platform_id)
        output.append({"platform_code": platform.code, "platform_name": platform.name, "url": destination.url})
    return {"id": link.id, "song_id": link.song_id, "slug": link.slug, "is_active": link.is_active, "click_count": link.click_count, "public_url": settings.public_app_url.rstrip("/") + "/s/" + link.slug, "destinations": output, "created_at": link.created_at}

def slugify(value: str):
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", "-", value).strip("-")[:48]

@router.post("", status_code=status.HTTP_201_CREATED)
def create_smart_link(payload: SmartLinkCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    song = db.scalar(select(Song).join(Artist).where(Song.id == payload.song_id, Artist.user_id == user.id))
    if not song:
        raise HTTPException(status_code=404, detail="Şarkı bulunamadı.")
    codes = [code.strip().lower() for code in payload.destinations]
    if len(set(codes)) != len(codes):
        raise HTTPException(status_code=422, detail="Her platform için yalnızca bir bağlantı ekleyin.")
    platform_rows = db.scalars(select(Platform).where(Platform.code.in_(codes), Platform.enabled.is_(True))).all()
    platform_map = {platform.code: platform for platform in platform_rows}
    missing = [code for code in codes if code not in platform_map]
    if missing:
        raise HTTPException(status_code=422, detail={"message": "Desteklenmeyen platform.", "platforms": missing})
    for code, url in payload.destinations.items():
        validate_destination(code.strip().lower(), str(url))
    slug = payload.slug or f"{slugify(song.title) or 'release'}-{secrets.token_hex(3)}"
    if db.scalar(select(SmartLink.id).where(SmartLink.slug == slug)):
        raise HTTPException(status_code=409, detail="Bu Smart Link adresi zaten kullanılıyor.")
    link = SmartLink(user_id=user.id, song_id=song.id, slug=slug, is_active=True, click_count=0)
    db.add(link)
    db.flush()
    for raw_code, url in payload.destinations.items():
        code = raw_code.strip().lower()
        db.add(SmartLinkDestination(smart_link_id=link.id, platform_id=platform_map[code].id, url=str(url)))
    db.commit()
    db.refresh(link)
    return serialize_link(db, link)

@router.get("")
def list_smart_links(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    links = db.scalars(select(SmartLink).where(SmartLink.user_id == user.id).order_by(SmartLink.created_at.desc())).all()
    return [serialize_link(db, link) for link in links]

@router.get("/public/{slug}")
def get_public_smart_link(slug: str, db: Session = Depends(get_db)):
    link = db.scalar(select(SmartLink).where(SmartLink.slug == slug, SmartLink.is_active.is_(True)))
    if not link:
        raise HTTPException(status_code=404, detail="Smart Link bulunamadı.")
    song = db.get(Song, link.song_id)
    artist = db.get(Artist, song.artist_id)
    return {"slug": link.slug, "song_title": song.title, "artist_name": artist.stage_name, "destinations": serialize_link(db, link)["destinations"]}

@router.get("/public/{slug}/qr")
def public_smart_link_qr(slug: str, db: Session = Depends(get_db)):
    link = db.scalar(select(SmartLink).where(SmartLink.slug == slug, SmartLink.is_active.is_(True)))
    if not link:
        raise HTTPException(status_code=404, detail="Smart Link bulunamadı.")
    public_url = settings.public_app_url.rstrip("/") + "/s/" + link.slug
    image = qrcode.make(public_url)
    stream = io.BytesIO()
    image.save(stream, format="PNG")
    stream.seek(0)
    return StreamingResponse(stream, media_type="image/png")

@router.get("/public/{slug}/go/{platform_code}")
def click_smart_link(slug: str, platform_code: str, request: Request, db: Session = Depends(get_db)):
    link = db.scalar(select(SmartLink).where(SmartLink.slug == slug, SmartLink.is_active.is_(True)))
    if not link:
        raise HTTPException(status_code=404, detail="Smart Link bulunamadı.")
    platform = db.scalar(select(Platform).where(Platform.code == platform_code))
    if not platform:
        raise HTTPException(status_code=404, detail="Platform bulunamadı.")
    destination = db.scalar(select(SmartLinkDestination).where(SmartLinkDestination.smart_link_id == link.id, SmartLinkDestination.platform_id == platform.id))
    if not destination:
        raise HTTPException(status_code=404, detail="Bu platform için bağlantı bulunamadı.")
    db.add(SmartLinkClick(smart_link_id=link.id, destination_id=destination.id, referrer=(request.headers.get("referer") or "")[:1000] or None, user_agent=(request.headers.get("user-agent") or "")[:500] or None))
    db.execute(update(SmartLink).where(SmartLink.id == link.id).values(click_count=SmartLink.click_count + 1))
    db.commit()
    return RedirectResponse(destination.url, status_code=302)

@router.get("/{link_id}")
def get_smart_link(link_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return serialize_link(db, owned_link(db, link_id, user))

@router.get("/{link_id}/qr")
def smart_link_qr(link_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    link = owned_link(db, link_id, user)
    public_url = settings.public_app_url.rstrip("/") + "/s/" + link.slug
    image = qrcode.make(public_url)
    stream = io.BytesIO()
    image.save(stream, format="PNG")
    stream.seek(0)
    return StreamingResponse(stream, media_type="image/png", headers={"Content-Disposition": f'inline; filename="smart-link-{link.slug}.png"'})

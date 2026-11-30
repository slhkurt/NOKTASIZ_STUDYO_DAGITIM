from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload
from app.adapters.distribution.registry import get_distribution_adapter
from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.album import Album
from app.models.artist import Artist
from app.models.distribution_event import DistributionEvent
from app.models.distribution_job import DistributionJob
from app.models.distribution_item import DistributionItem
from app.models.distribution_provider import DistributionProvider
from app.models.distribution_request import DistributionRequest
from app.models.platform import Platform
from app.models.song import Song
from app.models.song_asset import SongAsset
from app.models.song_rights import SongRights
from app.models.user import User
from app.core.config import settings
from app.schemas.distribution import DistributionRequestCreate, DistributionRequestResponse

router = APIRouter()

def owned_song(db: Session, song_id: int, user: User) -> Song:
    song = db.scalar(select(Song).join(Artist).where(Song.id == song_id, Artist.user_id == user.id))
    if not song:
        raise HTTPException(status_code=404, detail="Şarkı bulunamadı.")
    return song

def serialize_request(db: Session, request: DistributionRequest) -> dict:
    items = db.scalars(
        select(DistributionItem).options(joinedload(DistributionItem.platform))
        .where(DistributionItem.request_id == request.id).order_by(DistributionItem.id)
    ).all()
    return {
        "id": request.id, "artist_id": request.artist_id, "song_id": request.song_id,
        "provider_id": request.provider_id, "status": request.status, "mode": request.mode,
        "is_demo": request.is_demo, "idempotency_key": request.idempotency_key,
        "created_at": request.created_at,
        "items": [{
            "id": item.id, "platform_id": item.platform_id, "platform_code": item.platform.code,
            "platform_name": item.platform.name, "status": item.status, "message": item.message,
            "external_release_id": item.external_release_id, "platform_url": item.platform_url,
            "created_at": item.created_at
        } for item in items]
    }

@router.get("/integration-status")
def get_integration_status(user: User = Depends(get_current_user)):
    """Expose safe configuration readiness without disclosing partner credentials."""
    fields = {
        "provider_code": bool(settings.distribution_provider_code),
        "api_base_url": bool(settings.distribution_provider_api_base_url),
        "api_token": bool(settings.distribution_provider_api_token),
        "webhook_secret": bool(settings.distribution_provider_webhook_secret),
    }
    configured_count = sum(fields.values())
    if configured_count == 0:
        state = "awaiting_partner"
        next_steps = [
            "Select an authorized distribution partner and review its official API contract.",
            "Obtain production and sandbox credentials directly from that partner.",
            "Implement and test the vendor-specific adapter and webhook signature protocol.",
        ]
    elif configured_count < len(fields):
        state = "configuration_incomplete"
        next_steps = ["Complete the partner configuration in the server secret manager."]
    else:
        state = "adapter_pending"
        next_steps = [
            "Credentials are configured, but a vendor-specific adapter is not yet implemented.",
            "Validate the partner API contract, OAuth/signature scheme, retry policy and release status mapping.",
            "Run sandbox contract tests before enabling any live submission.",
        ]
    return {
        "state": state,
        "provider_code": settings.distribution_provider_code,
        "sandbox": settings.distribution_provider_sandbox,
        "configured_fields": fields,
        "configured": configured_count == len(fields),
        "adapter_available": False,
        "live_delivery_enabled": False,
        "webhook_processing_enabled": False,
        "next_steps": next_steps,
    }


@router.get("/platforms")
def list_platforms(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    platforms = db.scalars(select(Platform).where(Platform.enabled.is_(True)).order_by(Platform.id)).all()
    return [{"code": p.code, "name": p.name, "enabled": p.enabled} for p in platforms]

@router.post("/requests", response_model=DistributionRequestResponse, status_code=status.HTTP_201_CREATED)
def create_distribution_request(payload: DistributionRequestCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    song = owned_song(db, payload.song_id, user)
    if song.artist_id != payload.artist_id:
        raise HTTPException(status_code=422, detail="Seçilen sanatçı şarkıyla eşleşmiyor.")
    requested_codes = [code.strip().lower() for code in payload.platform_codes]
    if len(set(requested_codes)) != len(requested_codes):
        raise HTTPException(status_code=422, detail="Aynı platform birden fazla seçilemez.")

    existing = db.scalar(select(DistributionRequest).where(DistributionRequest.user_id == user.id, DistributionRequest.idempotency_key == payload.idempotency_key))
    if existing:
        existing_codes = db.scalars(select(Platform.code).join(DistributionItem, DistributionItem.platform_id == Platform.id).where(DistributionItem.request_id == existing.id)).all()
        if existing.song_id != song.id or set(existing_codes) != set(requested_codes):
            raise HTTPException(status_code=409, detail="Bu işlem anahtarı daha önce farklı bir dağıtım talebinde kullanılmış.")
        return serialize_request(db, existing)

    platforms = db.scalars(select(Platform).where(Platform.code.in_(requested_codes), Platform.enabled.is_(True))).all()
    platform_map = {p.code: p for p in platforms}
    unknown = [code for code in requested_codes if code not in platform_map]
    if unknown:
        raise HTTPException(status_code=422, detail={"message": "Desteklenmeyen veya devre dışı platform seçildi.", "platforms": unknown})

    audio = db.scalar(select(SongAsset).where(SongAsset.song_id == song.id, SongAsset.kind == "audio"))
    cover = db.scalar(select(SongAsset).where(SongAsset.song_id == song.id, SongAsset.kind == "cover"))
    rights = db.scalar(select(SongRights).where(SongRights.song_id == song.id))
    missing = []
    for field, valid in {
        "genre": bool(song.genre), "language": bool(song.language), "release_date": song.release_date is not None,
        "composer": bool(song.composer), "lyricist": bool(song.lyricist), "producer": bool(song.producer),
        "label": bool(song.label), "copyright_owner": bool(song.copyright_owner),
        "phonogram_copyright": bool(song.phonogram_copyright), "copyright_notice": bool(song.copyright_notice),
        "audio_file": audio is not None, "cover_artwork": cover is not None, "rights_declaration": rights is not None
    }.items():
        if not valid:
            missing.append(field)
    if missing:
        raise HTTPException(status_code=422, detail={"message": "Dağıtım incelemesi için gerekli bilgiler eksik.", "missing_fields": missing})

    artist = db.get(Artist, song.artist_id)
    provider = db.scalar(select(DistributionProvider).where(DistributionProvider.code == "internal_review", DistributionProvider.is_active.is_(True)))
    if not provider:
        raise HTTPException(status_code=503, detail="İç inceleme sağlayıcısı yapılandırılmamış.")
    request = DistributionRequest(user_id=user.id, artist_id=artist.id, song_id=song.id, provider_id=provider.id, status="pending_review", mode="internal_review", is_demo=False, idempotency_key=payload.idempotency_key)
    db.add(request)
    db.flush()
    adapter = get_distribution_adapter(provider.code)
    db.add(DistributionEvent(request_id=request.id, event_type="request_created", message="Dağıtım inceleme talebi oluşturuldu. Henüz harici platforma teslim edilmedi.", details={"platform_codes": requested_codes, "mode": "internal_review"}))
    for code in requested_codes:
        platform = platform_map[code]
        result = adapter.submit_release(request.id, code)
        item = DistributionItem(request_id=request.id, platform_id=platform.id, status=result.status, message=result.message, external_release_id=result.external_release_id, platform_url=result.platform_url)
        db.add(item)
        db.flush()
        db.add(DistributionJob(request_id=request.id, item_id=item.id, status="awaiting_manual_review"))
        db.add(DistributionEvent(request_id=request.id, item_id=item.id, event_type="queued_for_internal_review", message=result.message, details={"platform_code": code, "external_submission": False, "job_status": "awaiting_manual_review"}))
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(request)
    return serialize_request(db, request)

@router.get("/requests", response_model=list[DistributionRequestResponse])
def list_distribution_requests(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    requests = db.scalars(select(DistributionRequest).where(DistributionRequest.user_id == user.id).order_by(DistributionRequest.created_at.desc())).all()
    return [serialize_request(db, request) for request in requests]

@router.get("/requests/{request_id}", response_model=DistributionRequestResponse)
def get_distribution_request(request_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    request = db.scalar(select(DistributionRequest).where(DistributionRequest.id == request_id, DistributionRequest.user_id == user.id))
    if not request:
        raise HTTPException(status_code=404, detail="Dağıtım talebi bulunamadı.")
    return serialize_request(db, request)

@router.post("/requests/{request_id}/cancel", response_model=DistributionRequestResponse)
def cancel_distribution_request(request_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    request = db.scalar(select(DistributionRequest).where(DistributionRequest.id == request_id, DistributionRequest.user_id == user.id))
    if not request:
        raise HTTPException(status_code=404, detail="Dağıtım talebi bulunamadı.")
    if request.status != "pending_review":
        raise HTTPException(status_code=409, detail="Yalnızca iç incelemede bekleyen talepler iptal edilebilir.")
    request.status = "cancelled"
    items = db.scalars(select(DistributionItem).where(DistributionItem.request_id == request.id)).all()
    for item in items:
        item.status = "cancelled"
        db.add(DistributionEvent(request_id=request.id, item_id=item.id, event_type="request_cancelled", message="Sanatçı tarafından iptal edildi.", details={}))
    db.add(DistributionEvent(request_id=request.id, event_type="request_cancelled", message="Dağıtım talebi sanatçı tarafından iptal edildi.", details={}))
    request.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(request)
    return serialize_request(db, request)

@router.get("/requests/{request_id}/events")
def list_distribution_events(request_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    request = db.scalar(select(DistributionRequest).where(DistributionRequest.id == request_id, DistributionRequest.user_id == user.id))
    if not request:
        raise HTTPException(status_code=404, detail="Dağıtım talebi bulunamadı.")
    events = db.scalars(select(DistributionEvent).where(DistributionEvent.request_id == request_id).order_by(DistributionEvent.created_at, DistributionEvent.id)).all()
    return [{"id": event.id, "item_id": event.item_id, "event_type": event.event_type, "message": event.message, "details": event.details, "created_at": event.created_at} for event in events]

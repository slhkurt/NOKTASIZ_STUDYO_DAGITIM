import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.database.session import get_db
from app.models.artist import Artist
from app.models.royalty_split_invitation import RoyaltySplitInvitation
from app.models.song import Song
from app.models.song_royalty_split import SongRoyaltySplit
from app.models.user import User
from app.services.royalty_agreements import record_royalty_agreement_version
from app.schemas.royalty_invitation import RoyaltyInvitationCreate, RoyaltyInvitationRespond
from app.services.email_delivery import send_email

router = APIRouter()
INVITATION_TTL_DAYS = 7


def _owned_song(db: Session, song_id: int, user: User) -> Song:
    song = db.scalar(select(Song).join(Artist).where(Song.id == song_id, Artist.user_id == user.id))
    if not song:
        raise HTTPException(status_code=404, detail="Şarkı bulunamadı.")
    return song


def _expire_pending(db: Session, song_id: int | None = None) -> None:
    now = datetime.now(timezone.utc)
    query = select(RoyaltySplitInvitation).where(
        RoyaltySplitInvitation.status == "pending",
        RoyaltySplitInvitation.expires_at <= now,
    )
    if song_id is not None:
        query = query.where(RoyaltySplitInvitation.song_id == song_id)
    for invitation in db.scalars(query).all():
        invitation.status = "expired"


def _serialize(row: RoyaltySplitInvitation) -> dict:
    return {
        "id": row.id,
        "song_id": row.song_id,
        "invited_email": row.invited_email,
        "beneficiary_name": row.beneficiary_name,
        "role": row.role,
        "share_bps": row.share_bps,
        "share_percent": f"{row.share_bps / 100:.2f}",
        "status": row.status,
        "expires_at": row.expires_at,
        "responded_at": row.responded_at,
        "created_at": row.created_at,
    }


@router.post("/songs/{song_id}/royalty-invitations", status_code=status.HTTP_201_CREATED)
def create_invitation(
    song_id: int,
    payload: RoyaltyInvitationCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    song = _owned_song(db, song_id, user)
    _expire_pending(db, song_id)
    db.flush()
    db.scalar(select(Song).where(Song.id == song.id).with_for_update())
    email = str(payload.invited_email).strip().lower()
    if email == user.email.lower():
        raise HTTPException(status_code=422, detail="Kendi hesabınıza iş birliği daveti gönderemezsiniz.")
    existing = db.scalar(select(RoyaltySplitInvitation).where(
        RoyaltySplitInvitation.song_id == song_id,
        func.lower(RoyaltySplitInvitation.invited_email) == email,
        RoyaltySplitInvitation.status == "pending",
    ))
    if existing:
        raise HTTPException(status_code=409, detail="Bu e-posta adresine zaten bekleyen bir davet gönderilmiş.")
    allocated = db.scalar(select(func.coalesce(func.sum(SongRoyaltySplit.share_bps), 0)).where(SongRoyaltySplit.song_id == song_id)) or 0
    reserved = db.scalar(select(func.coalesce(func.sum(RoyaltySplitInvitation.share_bps), 0)).where(
        RoyaltySplitInvitation.song_id == song_id,
        RoyaltySplitInvitation.status == "pending",
    )) or 0
    if allocated + reserved + payload.share_bps > 10000:
        raise HTTPException(status_code=422, detail={
            "message": "Kabul edilmiş ve bekleyen davet payları toplamı %100'ü aşamaz.",
            "allocated_share_bps": allocated,
            "reserved_share_bps": reserved,
            "remaining_share_bps": 10000 - allocated - reserved,
        })
    raw_token = secrets.token_urlsafe(36)
    row = RoyaltySplitInvitation(
        song_id=song_id,
        invited_by=user.id,
        invited_email=email,
        beneficiary_name=payload.beneficiary_name.strip(),
        role=payload.role,
        share_bps=payload.share_bps,
        token_hash=hashlib.sha256(raw_token.encode()).hexdigest(),
        status="pending",
        expires_at=datetime.now(timezone.utc) + timedelta(days=INVITATION_TTL_DAYS),
    )
    db.add(row)
    db.flush()
    record_royalty_agreement_version(db, song_id, user.id, "invitation_created")
    db.commit()
    db.refresh(row)
    invitation_url = f"{settings.public_app_url.rstrip('/')}/?royalty_invite={raw_token}"
    body = (
        f"Merhaba {row.beneficiary_name},\n\n"
        f"{song.title} adlı eser için NOKTASIZ STÜDYO üzerinden %{row.share_bps / 100:.2f} "
        f"({row.role}) telif payı daveti aldınız.\n\n"
        "Payı kabul etmek veya reddetmek için hesabınıza giriş yapıp aşağıdaki bağlantıyı açın. "
        "Kabul için hesabınızın e-posta adresi bu davet adresiyle eşleşmeli ve doğrulanmış olmalıdır.\n"
        f"{invitation_url}\n\n"
        f"Davet {INVITATION_TTL_DAYS} gün içinde sona erer. Bu davet otomatik ödeme veya hukuki hak sahipliği doğrulaması değildir."
    )
    try:
        email_sent = send_email(email, "NOKTASIZ STÜDYO – Telif payı daveti", body)
    except Exception:
        email_sent = False
    return {**_serialize(row), "email_sent": email_sent, "invitation_url": invitation_url}


@router.get("/songs/{song_id}/royalty-invitations")
def list_invitations(
    song_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    _owned_song(db, song_id, user)
    _expire_pending(db, song_id)
    db.commit()
    rows = db.scalars(select(RoyaltySplitInvitation).where(
        RoyaltySplitInvitation.song_id == song_id,
        RoyaltySplitInvitation.invited_by == user.id,
    ).order_by(RoyaltySplitInvitation.created_at.desc())).all()
    return [_serialize(row) for row in rows]


@router.delete("/songs/{song_id}/royalty-invitations/{invitation_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_invitation(
    song_id: int,
    invitation_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    _owned_song(db, song_id, user)
    row = db.scalar(select(RoyaltySplitInvitation).where(
        RoyaltySplitInvitation.id == invitation_id,
        RoyaltySplitInvitation.song_id == song_id,
        RoyaltySplitInvitation.invited_by == user.id,
    ))
    if not row:
        raise HTTPException(status_code=404, detail="Davet bulunamadı.")
    if row.status != "pending":
        raise HTTPException(status_code=409, detail="Yalnızca bekleyen davetler iptal edilebilir.")
    row.status = "revoked"
    row.responded_at = datetime.now(timezone.utc)
    record_royalty_agreement_version(db, song_id, user.id, "invitation_revoked")
    db.commit()


@router.post("/respond")
def respond_to_invitation(
    payload: RoyaltyInvitationRespond,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not user.is_verified:
        raise HTTPException(status_code=403, detail="Davet yanıtlamak için e-posta adresinizi doğrulamalısınız.")
    token_hash = hashlib.sha256(payload.token.encode()).hexdigest()
    row = db.scalar(select(RoyaltySplitInvitation).where(RoyaltySplitInvitation.token_hash == token_hash).with_for_update())
    if not row:
        raise HTTPException(status_code=404, detail="Davet bağlantısı geçersiz.")
    now = datetime.now(timezone.utc)
    expires_at = row.expires_at if row.expires_at.tzinfo else row.expires_at.replace(tzinfo=timezone.utc)
    if row.status == "pending" and expires_at <= now:
        row.status = "expired"
        db.commit()
        raise HTTPException(status_code=410, detail="Davetin süresi dolmuş.")
    if row.status != "pending":
        raise HTTPException(status_code=409, detail="Bu davet daha önce yanıtlanmış veya iptal edilmiş.")
    if user.email.lower() != row.invited_email.lower():
        raise HTTPException(status_code=403, detail="Davet yalnızca davet gönderilen ve e-postası doğrulanmış hesap tarafından yanıtlanabilir.")
    row.status = "accepted" if payload.decision == "accept" else "rejected"
    row.responded_at = now
    if payload.decision == "accept":
        db.add(SongRoyaltySplit(
            song_id=row.song_id,
            beneficiary_name=row.beneficiary_name,
            role=row.role,
            share_bps=row.share_bps,
        ))
        row.accepted_by = user.id
    db.flush()
    record_royalty_agreement_version(db, row.song_id, user.id, "invitation_accepted" if payload.decision == "accept" else "invitation_rejected")
    db.commit()
    db.refresh(row)
    return {"invitation": _serialize(row), "message": "Davet yanıtınız kaydedildi."}

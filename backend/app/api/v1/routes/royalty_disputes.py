from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.artist import Artist
from app.models.royalty_dispute import RoyaltyDispute, RoyaltyDisputeEvent
from app.models.royalty_split_invitation import RoyaltySplitInvitation
from app.models.song import Song
from app.models.song_royalty_split import SongRoyaltySplit
from app.models.user import User
from app.schemas.royalty_dispute import RoyaltyDisputeCreate, RoyaltyDisputeMessage, RoyaltyDisputeResolve

router = APIRouter()


def _owner_song(db: Session, song_id: int, user: User):
    return db.scalar(select(Song).join(Artist).where(Song.id == song_id, Artist.user_id == user.id))


def _participant(db: Session, dispute: RoyaltyDispute, user: User) -> bool:
    if user.id in (dispute.opened_by, dispute.respondent_id):
        return True
    return False


def _event(db: Session, dispute_id: int, actor_id: int, event_type: str, message: str | None = None):
    db.add(RoyaltyDisputeEvent(
        dispute_id=dispute_id, actor_id=actor_id, event_type=event_type,
        message=message, created_at=datetime.now(timezone.utc),
    ))


def _serialize(row: RoyaltyDispute):
    return {
        "id": row.id, "song_id": row.song_id, "split_id": row.split_id,
        "opened_by": row.opened_by, "respondent_id": row.respondent_id,
        "subject": row.subject, "description": row.description,
        "status": row.status, "resolution": row.resolution,
        "created_at": row.created_at.isoformat(), "updated_at": row.updated_at.isoformat(),
        "resolved_at": row.resolved_at.isoformat() if row.resolved_at else None,
    }


def _load_participant_dispute(db: Session, dispute_id: int, user: User) -> RoyaltyDispute:
    row = db.get(RoyaltyDispute, dispute_id)
    if not row or not _participant(db, row, user):
        raise HTTPException(status_code=404, detail="Uyuşmazlık kaydı bulunamadı.")
    return row


@router.post("/songs/{song_id}/disputes", status_code=status.HTTP_201_CREATED)
def open_dispute(song_id: int, payload: RoyaltyDisputeCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    song = db.get(Song, song_id)
    if not song:
        raise HTTPException(status_code=404, detail="Şarkı bulunamadı.")
    owner = _owner_song(db, song_id, user) is not None
    split = None
    invitation = None
    if payload.split_id is not None:
        split = db.scalar(select(SongRoyaltySplit).where(SongRoyaltySplit.id == payload.split_id, SongRoyaltySplit.song_id == song_id))
        if not split:
            raise HTTPException(status_code=404, detail="Telif payı kaydı bulunamadı.")
        invitation = db.scalar(select(RoyaltySplitInvitation).where(
            RoyaltySplitInvitation.song_id == song_id,
            RoyaltySplitInvitation.status == "accepted",
            RoyaltySplitInvitation.beneficiary_name == split.beneficiary_name,
            RoyaltySplitInvitation.role == split.role,
            RoyaltySplitInvitation.share_bps == split.share_bps,
        ).order_by(RoyaltySplitInvitation.responded_at.desc()))
    if not owner:
        if not invitation or invitation.accepted_by != user.id:
            raise HTTPException(status_code=404, detail="Şarkı veya uyuşmazlık açma yetkiniz bulunamadı.")
    respondent_id = invitation.accepted_by if owner and invitation else (song.artist.user_id if not owner else None)
    row = RoyaltyDispute(
        song_id=song_id, split_id=split.id if split else None,
        opened_by=user.id, respondent_id=respondent_id,
        subject=payload.subject.strip(), description=payload.description.strip(),
        status="open", created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc),
    )
    db.add(row)
    db.flush()
    _event(db, row.id, user.id, "opened", payload.description.strip())
    db.commit()
    db.refresh(row)
    return _serialize(row)


@router.get("/songs/{song_id}/disputes")
def list_disputes(song_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    owner = _owner_song(db, song_id, user) is not None
    if not owner:
        accepted = db.scalar(select(RoyaltySplitInvitation.id).where(
            RoyaltySplitInvitation.song_id == song_id,
            RoyaltySplitInvitation.accepted_by == user.id,
            RoyaltySplitInvitation.status == "accepted",
        ))
        if not accepted:
            raise HTTPException(status_code=404, detail="Şarkı bulunamadı.")
    query = select(RoyaltyDispute).where(RoyaltyDispute.song_id == song_id)
    if not owner:
        query = query.where((RoyaltyDispute.opened_by == user.id) | (RoyaltyDispute.respondent_id == user.id))
    return [_serialize(row) for row in db.scalars(query.order_by(RoyaltyDispute.created_at.desc())).all()]


@router.get("/{dispute_id}")
def get_dispute(dispute_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    row = _load_participant_dispute(db, dispute_id, user)
    events = db.scalars(select(RoyaltyDisputeEvent).where(RoyaltyDisputeEvent.dispute_id == dispute_id).order_by(RoyaltyDisputeEvent.created_at.asc(), RoyaltyDisputeEvent.id.asc())).all()
    return {**_serialize(row), "events": [
        {"id": item.id, "actor_id": item.actor_id, "event_type": item.event_type, "message": item.message, "created_at": item.created_at.isoformat()}
        for item in events
    ]}


@router.post("/{dispute_id}/respond")
def respond_dispute(dispute_id: int, payload: RoyaltyDisputeMessage, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    row = _load_participant_dispute(db, dispute_id, user)
    if row.status not in ("open", "responded") or user.id == row.opened_by:
        raise HTTPException(status_code=409, detail="Bu uyuşmazlığa yanıt verilemez.")
    row.status = "responded"
    row.updated_at = datetime.now(timezone.utc)
    _event(db, row.id, user.id, "response", payload.message.strip())
    db.commit()
    return {"message": "Yanıt kaydedildi.", "dispute": _serialize(row)}


@router.post("/{dispute_id}/resolve")
def resolve_dispute(dispute_id: int, payload: RoyaltyDisputeResolve, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    row = _load_participant_dispute(db, dispute_id, user)
    song = db.get(Song, row.song_id)
    is_owner = _owner_song(db, row.song_id, user) is not None
    if not is_owner:
        raise HTTPException(status_code=403, detail="Uyuşmazlığı yalnızca katalog sahibi sonuçlandırabilir.")
    if row.status not in ("open", "responded"):
        raise HTTPException(status_code=409, detail="Yalnızca açık uyuşmazlıklar sonuçlandırılabilir.")
    row.status = "resolved"
    row.resolution = payload.resolution.strip()
    row.resolved_at = datetime.now(timezone.utc)
    row.updated_at = row.resolved_at
    _event(db, row.id, user.id, "resolved", row.resolution)
    db.commit()
    return {"message": "Uyuşmazlık sonucu kaydedildi.", "dispute": _serialize(row)}


@router.post("/{dispute_id}/withdraw")
def withdraw_dispute(dispute_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    row = _load_participant_dispute(db, dispute_id, user)
    if row.opened_by != user.id or row.status not in ("open", "responded"):
        raise HTTPException(status_code=409, detail="Yalnızca açtığınız ve henüz sonuçlanmamış uyuşmazlığı geri çekebilirsiniz.")
    row.status = "withdrawn"
    row.updated_at = datetime.now(timezone.utc)
    _event(db, row.id, user.id, "withdrawn", "Uyuşmazlık açan kullanıcı tarafından geri çekildi.")
    db.commit()
    return {"message": "Uyuşmazlık geri çekildi.", "dispute": _serialize(row)}

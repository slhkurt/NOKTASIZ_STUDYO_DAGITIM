"""Administrator-only review queue for account deletion requests.

A review decision never deletes or deactivates the user, catalogue, rights,
royalty or financial records. It records an auditable decision for a separate
manual legal/operational process.
"""
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_admin_user
from app.database.session import get_db
from app.models.account_deletion_event import AccountDeletionEvent
from app.models.account_deletion_request import AccountDeletionRequest
from app.models.user import User

router = APIRouter()


class DeletionReviewPayload(BaseModel):
    decision: Literal["approve_manual_review", "reject"]
    note: str = Field(min_length=10, max_length=2000)


@router.get("")
def list_deletion_requests(
    status_filter: str | None = Query(default=None, alias="status", pattern="^(pending_review|cancelled|reviewed_approved|reviewed_rejected)$"),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    query = select(AccountDeletionRequest, User.email).join(User, User.id == AccountDeletionRequest.user_id)
    if status_filter:
        query = query.where(AccountDeletionRequest.status == status_filter)
    rows = db.execute(query.order_by(AccountDeletionRequest.created_at.desc(), AccountDeletionRequest.id.desc()).offset(offset).limit(limit)).all()
    total_query = select(AccountDeletionRequest.id)
    if status_filter:
        total_query = total_query.where(AccountDeletionRequest.status == status_filter)
    total = len(db.scalars(total_query).all())
    return {
        "items": [
            {
                "id": request.id,
                "user_id": request.user_id,
                "email": email,
                "status": request.status,
                "reason": request.reason,
                "created_at": request.created_at,
                "cancelled_at": request.cancelled_at,
                "reviewed_by": request.reviewed_by,
                "reviewed_at": request.reviewed_at,
            }
            for request, email in rows
        ],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/{request_id}/events")
def list_deletion_request_events(
    request_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    request = db.get(AccountDeletionRequest, request_id)
    if not request:
        raise HTTPException(status_code=404, detail="Hesap silme talebi bulunamadı.")
    events = db.scalars(
        select(AccountDeletionEvent)
        .where(AccountDeletionEvent.request_id == request_id)
        .order_by(AccountDeletionEvent.created_at, AccountDeletionEvent.id)
    ).all()
    return {
        "request_id": request_id,
        "events": [
            {
                "id": event.id,
                "actor_user_id": event.actor_user_id,
                "event_type": event.event_type,
                "previous_status": event.previous_status,
                "new_status": event.new_status,
                "note": event.note,
                "created_at": event.created_at,
            }
            for event in events
        ],
    }


@router.post("/{request_id}/review")
def review_deletion_request(
    request_id: int,
    payload: DeletionReviewPayload,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    request = db.scalar(
        select(AccountDeletionRequest)
        .where(AccountDeletionRequest.id == request_id)
        .with_for_update()
    )
    if not request:
        raise HTTPException(status_code=404, detail="Hesap silme talebi bulunamadı.")
    if request.user_id == admin.id:
        raise HTTPException(status_code=403, detail="Yönetici kendi hesap silme talebini inceleyemez.")
    if request.status != "pending_review":
        raise HTTPException(status_code=409, detail="Yalnızca bekleyen talepler incelenebilir.")

    previous = request.status
    now = datetime.now(timezone.utc)
    new_status = "reviewed_approved" if payload.decision == "approve_manual_review" else "reviewed_rejected"
    request.status = new_status
    request.reviewed_by = admin.id
    request.reviewed_at = now
    db.add(
        AccountDeletionEvent(
            request_id=request.id,
            actor_user_id=admin.id,
            event_type="review_approved" if payload.decision == "approve_manual_review" else "review_rejected",
            previous_status=previous,
            new_status=new_status,
            note=payload.note.strip(),
            created_at=now,
        )
    )
    db.commit()
    return {
        "id": request.id,
        "status": new_status,
        "message": "İnceleme kararı kaydedildi. Bu işlem hesabı, kataloğu veya mali/telif kayıtlarını silmez; manuel hukuki ve operasyonel süreç ayrıca yürütülmelidir.",
    }

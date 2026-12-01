"""Authenticated account data export endpoints.

Exports contain user-owned catalog and workflow records. Secrets, password hashes,
refresh sessions, email action tokens, raw storage paths and invitation token hashes
are intentionally excluded.
"""
from fastapi.encoders import jsonable_encoder
from datetime import datetime, timezone
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.artist import Artist
from app.models.song import Song
from app.models.platform_artist_profile import PlatformArtistProfile
from app.models.song_contributor import SongContributor
from app.models.song_rights import SongRights
from app.models.song_rights_history import SongRightsHistory
from app.models.metadata_version import MetadataVersion
from app.models.song_asset import SongAsset
from app.models.catalog_identifier import CatalogIdentifier
from app.models.song_royalty_split import SongRoyaltySplit
from app.models.royalty_split_invitation import RoyaltySplitInvitation
from app.models.royalty_dispute import RoyaltyDispute, RoyaltyDisputeEvent
from app.models.royalty_agreement_version import RoyaltyAgreementVersion
from app.models.distribution_request import DistributionRequest
from app.models.distribution_item import DistributionItem
from app.models.distribution_job import DistributionJob
from app.models.smart_link import SmartLink
from app.models.smart_link_destination import SmartLinkDestination
from app.models.seo_plan import SeoPlan
from app.models.promotional_content import PromotionalContent
from app.models.revenue_report import RevenueReport
from app.models.revenue_report_item import RevenueReportItem
from app.models.royalty_calculation import RoyaltyCalculation
from app.models.royalty_calculation_item import RoyaltyCalculationItem
from app.models.royalty_calculation_split import RoyaltyCalculationSplit
from app.models.platform_metric import PlatformMetric
from app.models.user import User
from app.models.account_deletion_request import AccountDeletionRequest
from app.models.account_deletion_event import AccountDeletionEvent
from app.core.security import verify_password

router = APIRouter()


class AccountDeletionRequestPayload(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    confirmation: str = Field(min_length=1, max_length=32)
    reason: str | None = Field(default=None, max_length=2000)


def _rows(db: Session, model, criterion, excluded=()):
    result = []
    for row in db.scalars(select(model).where(criterion)).all():
        item = {column.name: getattr(row, column.name) for column in model.__table__.columns if column.name not in excluded}
        result.append(item)
    return result


@router.get("/export")
def export_account_data(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    artists = db.scalars(select(Artist).where(Artist.user_id == user.id).order_by(Artist.id)).all()
    artist_ids = [row.id for row in artists]
    songs = db.scalars(select(Song).where(Song.artist_id.in_(artist_ids)).order_by(Song.id)).all() if artist_ids else []
    song_ids = [row.id for row in songs]

    requests = db.scalars(select(DistributionRequest).where(DistributionRequest.user_id == user.id)).all()
    request_ids = [row.id for row in requests]
    smart_links = db.scalars(select(SmartLink).where(SmartLink.user_id == user.id)).all()
    smart_link_ids = [row.id for row in smart_links]
    disputes = db.scalars(select(RoyaltyDispute).where(RoyaltyDispute.song_id.in_(song_ids))).all() if song_ids else []
    dispute_ids = [row.id for row in disputes]
    reports = db.scalars(select(RevenueReport).where(RevenueReport.user_id == user.id)).all()
    report_ids = [row.id for row in reports]
    calculations = db.scalars(select(RoyaltyCalculation).where(RoyaltyCalculation.user_id == user.id)).all()
    calculation_ids = [row.id for row in calculations]
    calculation_items = db.scalars(select(RoyaltyCalculationItem).where(RoyaltyCalculationItem.calculation_id.in_(calculation_ids))).all() if calculation_ids else []
    calculation_item_ids = [row.id for row in calculation_items]

    def by_song(model, excluded=()):
        return _rows(db, model, model.song_id.in_(song_ids), excluded) if song_ids else []

    data = {
        "export_version": 1,
        "account_deletion_requests": _rows(db, AccountDeletionRequest, AccountDeletionRequest.user_id == user.id),
        "account": {
            "id": user.id,
            "email": user.email,
            "role": user.role,
            "is_active": user.is_active,
            "is_verified": user.is_verified,
            "created_at": user.created_at,
        },
        "artists": [{column.name: getattr(row, column.name) for column in Artist.__table__.columns if column.name != "image_key"} for row in artists],
        "songs": [{column.name: getattr(row, column.name) for column in Song.__table__.columns} for row in songs],
        "platform_artist_profiles": _rows(db, PlatformArtistProfile, PlatformArtistProfile.artist_id.in_(artist_ids)) if artist_ids else [],
        "song_contributors": by_song(SongContributor),
        "song_rights": by_song(SongRights),
        "song_rights_history": by_song(SongRightsHistory),
        "metadata_versions": by_song(MetadataVersion),
        "song_assets": by_song(SongAsset, excluded=("storage_key",)),
        "catalog_identifiers": _rows(db, CatalogIdentifier, (CatalogIdentifier.assigned_by == user.id) | (CatalogIdentifier.song_id.in_(song_ids))) if song_ids else _rows(db, CatalogIdentifier, CatalogIdentifier.assigned_by == user.id),
        "song_royalty_splits": by_song(SongRoyaltySplit),
        "royalty_split_invitations": by_song(RoyaltySplitInvitation, excluded=("token_hash",)),
        "royalty_disputes": [{column.name: getattr(row, column.name) for column in RoyaltyDispute.__table__.columns} for row in disputes],
        "royalty_dispute_events": _rows(db, RoyaltyDisputeEvent, RoyaltyDisputeEvent.dispute_id.in_(dispute_ids)) if dispute_ids else [],
        "royalty_agreement_versions": by_song(RoyaltyAgreementVersion),
        "distribution_requests": [{column.name: getattr(row, column.name) for column in DistributionRequest.__table__.columns} for row in requests],
        "distribution_items": _rows(db, DistributionItem, DistributionItem.request_id.in_(request_ids)) if request_ids else [],
        "distribution_jobs": _rows(db, DistributionJob, DistributionJob.request_id.in_(request_ids)) if request_ids else [],
        "smart_links": [{column.name: getattr(row, column.name) for column in SmartLink.__table__.columns} for row in smart_links],
        "smart_link_destinations": _rows(db, SmartLinkDestination, SmartLinkDestination.smart_link_id.in_(smart_link_ids)) if smart_link_ids else [],
        "seo_plans": _rows(db, SeoPlan, SeoPlan.user_id == user.id),
        "promotional_contents": _rows(db, PromotionalContent, PromotionalContent.user_id == user.id),
        "revenue_reports": [{column.name: getattr(row, column.name) for column in RevenueReport.__table__.columns} for row in reports],
        "revenue_report_items": _rows(db, RevenueReportItem, RevenueReportItem.report_id.in_(report_ids)) if report_ids else [],
        "royalty_calculations": [{column.name: getattr(row, column.name) for column in RoyaltyCalculation.__table__.columns} for row in calculations],
        "royalty_calculation_items": [{column.name: getattr(row, column.name) for column in RoyaltyCalculationItem.__table__.columns} for row in calculation_items],
        "royalty_calculation_splits": _rows(db, RoyaltyCalculationSplit, RoyaltyCalculationSplit.calculation_item_id.in_(calculation_item_ids)) if calculation_item_ids else [],
        "platform_metrics": by_song(PlatformMetric),
        "excluded": ["password hashes", "refresh tokens and sessions", "email action tokens", "invitation token hashes", "private storage keys"],
    }
    return JSONResponse(
        content=jsonable_encoder(data),
        headers={"Content-Disposition": 'attachment; filename="noktasiz-account-export.json"'},
    )


@router.get("/deletion-request")
def get_deletion_request(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    request = db.scalar(
        select(AccountDeletionRequest)
        .where(AccountDeletionRequest.user_id == user.id)
        .order_by(AccountDeletionRequest.created_at.desc())
        .limit(1)
    )
    if not request:
        return {"request": None}
    return {"request": {"id": request.id, "status": request.status, "reason": request.reason, "created_at": request.created_at, "cancelled_at": request.cancelled_at, "reviewed_at": request.reviewed_at}}


@router.post("/deletion-request", status_code=status.HTTP_201_CREATED)
def create_deletion_request(payload: AccountDeletionRequestPayload, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if payload.confirmation != "HESABIMI SİL":
        raise HTTPException(status_code=400, detail="Onay metni tam olarak HESABIMI SİL olmalıdır.")
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Mevcut şifre hatalı.")
    pending = db.scalar(
        select(AccountDeletionRequest).where(
            AccountDeletionRequest.user_id == user.id,
            AccountDeletionRequest.status == "pending_review",
        )
    )
    if pending:
        raise HTTPException(status_code=409, detail="Zaten değerlendirmede olan bir hesap silme talebin var.")
    request = AccountDeletionRequest(user_id=user.id, status="pending_review", reason=(payload.reason or "").strip() or None)
    db.add(request)
    db.flush()
    db.add(AccountDeletionEvent(request_id=request.id, actor_user_id=user.id, event_type="request_created", previous_status=None, new_status="pending_review", note=(payload.reason or "").strip() or None))
    db.commit()
    db.refresh(request)
    return {"id": request.id, "status": request.status, "message": "Hesap silme talebin kaydedildi. Hesabın bu aşamada silinmedi; inceleme ve onay gerekir."}


@router.post("/deletion-request/cancel")
def cancel_deletion_request(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    request = db.scalar(
        select(AccountDeletionRequest).where(
            AccountDeletionRequest.user_id == user.id,
            AccountDeletionRequest.status == "pending_review",
        ).order_by(AccountDeletionRequest.created_at.desc()).limit(1)
    )
    if not request:
        raise HTTPException(status_code=404, detail="İptal edilebilecek bekleyen bir talep bulunamadı.")
    previous = request.status
    request.status = "cancelled"
    request.cancelled_at = datetime.now(timezone.utc)
    db.add(AccountDeletionEvent(request_id=request.id, actor_user_id=user.id, event_type="request_cancelled", previous_status=previous, new_status="cancelled", note="Kullanıcı tarafından iptal edildi."))
    db.commit()
    return {"message": "Hesap silme talebin iptal edildi.", "status": request.status}

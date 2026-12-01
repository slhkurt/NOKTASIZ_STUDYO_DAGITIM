from datetime import datetime, timezone
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.royalty_agreement_version import RoyaltyAgreementVersion
from app.models.royalty_split_invitation import RoyaltySplitInvitation
from app.models.song import Song
from app.models.song_royalty_split import SongRoyaltySplit


def record_royalty_agreement_version(db: Session, song_id: int, changed_by: int, change_type: str) -> RoyaltyAgreementVersion:
    # Serialize revision numbering with the same song-row lock used by allocation changes.
    db.scalar(select(Song).where(Song.id == song_id).with_for_update())
    db.flush()
    latest = db.scalar(select(func.max(RoyaltyAgreementVersion.version_number)).where(
        RoyaltyAgreementVersion.song_id == song_id
    )) or 0
    splits = db.scalars(select(SongRoyaltySplit).where(
        SongRoyaltySplit.song_id == song_id
    ).order_by(SongRoyaltySplit.id)).all()
    pending = db.scalars(select(RoyaltySplitInvitation).where(
        RoyaltySplitInvitation.song_id == song_id,
        RoyaltySplitInvitation.status == "pending",
    ).order_by(RoyaltySplitInvitation.id)).all()
    split_snapshot = [{
        "split_id": row.id,
        "beneficiary_name": row.beneficiary_name,
        "role": row.role,
        "share_bps": row.share_bps,
    } for row in splits]
    pending_snapshot = [{
        "invitation_id": row.id,
        "invited_email": row.invited_email,
        "beneficiary_name": row.beneficiary_name,
        "role": row.role,
        "share_bps": row.share_bps,
        "expires_at": row.expires_at.isoformat(),
    } for row in pending]
    snapshot = {
        "splits": split_snapshot,
        "pending_invitations": pending_snapshot,
        "allocated_share_bps": sum(row["share_bps"] for row in split_snapshot),
        "reserved_share_bps": sum(row["share_bps"] for row in pending_snapshot),
    }
    version = RoyaltyAgreementVersion(
        song_id=song_id,
        version_number=latest + 1,
        changed_by=changed_by,
        change_type=change_type,
        snapshot=snapshot,
        created_at=datetime.now(timezone.utc),
    )
    db.add(version)
    return version

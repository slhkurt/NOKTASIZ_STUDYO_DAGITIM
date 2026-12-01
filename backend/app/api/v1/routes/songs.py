from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core.config import settings
from app.database.session import get_db
from app.models.album import Album
from app.models.catalog_identifier import CatalogIdentifier
from app.models.artist import Artist
from app.models.metadata_version import MetadataVersion
from app.models.song import Song
from app.models.song_contributor import SongContributor
from app.models.song_rights import SongRights
from app.models.song_rights_history import SongRightsHistory
from app.models.song_royalty_split import SongRoyaltySplit
from app.models.royalty_split_invitation import RoyaltySplitInvitation
from app.models.royalty_agreement_version import RoyaltyAgreementVersion
from app.services.royalty_agreements import record_royalty_agreement_version
from app.models.song_asset import SongAsset
from app.models.user import User
from app.schemas.royalty_split import SongRoyaltySplitCreate
from app.schemas.song import AlbumCreate, AlbumResponse, ContributorCreate, ContributorUpdate, ContributorResponse, RightsAcceptance, RightsResponse, SongCreate, SongResponse, SongUpdate

router = APIRouter()
ALLOWED_FILTERS = {"draft", "pending_review", "processing", "live", "rejected", "failed"}

def owned_song(db: Session, song_id: int, user: User) -> Song:
    song = db.scalar(select(Song).join(Artist).where(Song.id == song_id, Artist.user_id == user.id))
    if not song:
        raise HTTPException(status_code=404, detail="Şarkı bulunamadı.")
    return song

def metadata_snapshot(song: Song) -> dict:
    return SongResponse.model_validate(song).model_dump(mode="json")

def add_metadata_version(db: Session, song: Song, user: User):
    latest = db.scalar(select(func.max(MetadataVersion.version_number)).where(MetadataVersion.song_id == song.id)) or 0
    db.add(MetadataVersion(song_id=song.id, version_number=latest + 1, snapshot=metadata_snapshot(song), changed_by=user.id))

@router.get("", response_model=list[SongResponse])
def list_songs(status_filter: str | None = Query(default=None, alias="status"), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if status_filter and status_filter not in ALLOWED_FILTERS:
        raise HTTPException(status_code=422, detail="Geçersiz şarkı durumu filtresi.")
    query = select(Song).join(Artist, Song.artist_id == Artist.id).where(Artist.user_id == user.id)
    if status_filter:
        query = query.where(Song.status == status_filter)
    return list(db.scalars(query.order_by(Song.created_at.desc())))

@router.post("", response_model=SongResponse, status_code=status.HTTP_201_CREATED)
def create_song(payload: SongCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    artist = db.scalar(select(Artist).where(Artist.id == payload.artist_id, Artist.user_id == user.id))
    if not artist:
        raise HTTPException(status_code=404, detail="Sanatçı profili bulunamadı.")
    if payload.album_id:
        album = db.scalar(select(Album).where(Album.id == payload.album_id, Album.artist_id == artist.id))
        if not album:
            raise HTTPException(status_code=404, detail="Albüm bulunamadı veya seçilen sanatçıya ait değil.")
    song = Song(**payload.model_dump())
    db.add(song)
    db.flush()
    if song.isrc:
        db.add(CatalogIdentifier(identifier_type="ISRC", value=song.isrc, song_id=song.id, source="existing_catalog", verification_status="provided_unverified", assigned_by=user.id))
    add_metadata_version(db, song, user)
    db.commit()
    db.refresh(song)
    return song

@router.post("/albums", response_model=AlbumResponse, status_code=status.HTTP_201_CREATED)
def create_album(payload: AlbumCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    artist = db.scalar(select(Artist).where(Artist.id == payload.artist_id, Artist.user_id == user.id))
    if not artist:
        raise HTTPException(status_code=404, detail="Sanatçı profili bulunamadı.")
    album = Album(**payload.model_dump())
    db.add(album)
    db.commit()
    db.refresh(album)
    return album

@router.get("/albums", response_model=list[AlbumResponse])
def list_albums(artist_id: int | None = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    query = select(Album).join(Artist).where(Artist.user_id == user.id)
    if artist_id is not None:
        query = query.where(Album.artist_id == artist_id)
    return list(db.scalars(query.order_by(Album.created_at.desc())))

@router.get("/{song_id}", response_model=SongResponse)
def get_song(song_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return owned_song(db, song_id, user)

@router.patch("/{song_id}", response_model=SongResponse)
def update_song(song_id: int, payload: SongUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    song = owned_song(db, song_id, user)
    changes = payload.model_dump(exclude_unset=True)
    if "album_id" in changes and changes["album_id"] is not None:
        album = db.scalar(select(Album).where(Album.id == changes["album_id"], Album.artist_id == song.artist_id))
        if not album:
            raise HTTPException(status_code=404, detail="Albüm bulunamadı veya şarkının sanatçısına ait değil.")
    for key, value in changes.items():
        setattr(song, key, value)
    db.flush()
    add_metadata_version(db, song, user)
    db.commit()
    db.refresh(song)
    return song

@router.delete("/{song_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_song(song_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    song = owned_song(db, song_id, user)
    db.delete(song)
    db.commit()

@router.post("/{song_id}/contributors", response_model=ContributorResponse, status_code=status.HTTP_201_CREATED)
def add_contributor(song_id: int, payload: ContributorCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    owned_song(db, song_id, user)
    contributor = SongContributor(song_id=song_id, **payload.model_dump())
    db.add(contributor)
    db.commit()
    db.refresh(contributor)
    return contributor

@router.patch("/{song_id}/contributors/{contributor_id}", response_model=ContributorResponse)
def update_contributor(song_id: int, contributor_id: int, payload: ContributorUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    owned_song(db, song_id, user)
    contributor = db.scalar(select(SongContributor).where(SongContributor.id == contributor_id, SongContributor.song_id == song_id))
    if contributor is None:
        raise HTTPException(status_code=404, detail="Katkıcı kaydı bulunamadı.")
    for key, value in payload.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(contributor, key, value)
    db.commit()
    db.refresh(contributor)
    return contributor


@router.delete("/{song_id}/contributors/{contributor_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_contributor(song_id: int, contributor_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    owned_song(db, song_id, user)
    contributor = db.scalar(select(SongContributor).where(SongContributor.id == contributor_id, SongContributor.song_id == song_id))
    if contributor is None:
        raise HTTPException(status_code=404, detail="Katkıcı kaydı bulunamadı.")
    db.delete(contributor)
    db.commit()


@router.get("/{song_id}/contributors", response_model=list[ContributorResponse])
def list_contributors(song_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    owned_song(db, song_id, user)
    return list(db.scalars(select(SongContributor).where(SongContributor.song_id == song_id).order_by(SongContributor.sort_order, SongContributor.id)))


@router.get("/{song_id}/royalty-splits")
def list_song_royalty_splits(song_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    owned_song(db, song_id, user)
    rows = db.scalars(select(SongRoyaltySplit).where(SongRoyaltySplit.song_id == song_id).order_by(SongRoyaltySplit.id)).all()
    return [{"id": row.id, "song_id": row.song_id, "beneficiary_name": row.beneficiary_name, "role": row.role, "share_bps": row.share_bps, "share_percent": f"{row.share_bps / 100:.2f}"} for row in rows]


@router.post("/{song_id}/royalty-splits", status_code=status.HTTP_201_CREATED)
def create_song_royalty_split(song_id: int, payload: SongRoyaltySplitCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    song = owned_song(db, song_id, user)
    db.scalar(select(Song).where(Song.id == song.id).with_for_update())
    current = db.scalar(select(func.coalesce(func.sum(SongRoyaltySplit.share_bps), 0)).where(SongRoyaltySplit.song_id == song_id)) or 0
    reserved = db.scalar(select(func.coalesce(func.sum(RoyaltySplitInvitation.share_bps), 0)).where(RoyaltySplitInvitation.song_id == song_id, RoyaltySplitInvitation.status == "pending")) or 0
    if current + reserved + payload.share_bps > 10000:
        raise HTTPException(status_code=422, detail={"message": "Katkıcı ve bekleyen davet payları toplamı %100'ü aşamaz.", "current_share_bps": current, "reserved_invitation_share_bps": reserved, "remaining_share_bps": 10000 - current - reserved})
    row = SongRoyaltySplit(song_id=song_id, **payload.model_dump())
    db.add(row)
    db.flush()
    record_royalty_agreement_version(db, song_id, user.id, "split_created")
    db.commit()
    db.refresh(row)
    return {"id": row.id, "song_id": row.song_id, "beneficiary_name": row.beneficiary_name, "role": row.role, "share_bps": row.share_bps, "share_percent": f"{row.share_bps / 100:.2f}"}


@router.delete("/{song_id}/royalty-splits/{split_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_song_royalty_split(song_id: int, split_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    owned_song(db, song_id, user)
    row = db.scalar(select(SongRoyaltySplit).where(SongRoyaltySplit.id == split_id, SongRoyaltySplit.song_id == song_id))
    if row is None:
        raise HTTPException(status_code=404, detail="Telif payı kaydı bulunamadı.")
    db.delete(row)
    db.flush()
    record_royalty_agreement_version(db, song_id, user.id, "split_deleted")
    db.commit()

@router.get("/{song_id}/royalty-agreements/versions")
def list_royalty_agreement_versions(song_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    owned_song(db, song_id, user)
    rows = db.scalars(select(RoyaltyAgreementVersion).where(RoyaltyAgreementVersion.song_id == song_id).order_by(RoyaltyAgreementVersion.version_number.desc()))
    return [{"id": row.id, "song_id": row.song_id, "version_number": row.version_number, "changed_by": row.changed_by, "change_type": row.change_type, "snapshot": row.snapshot, "created_at": row.created_at.isoformat()} for row in rows]

@router.post("/{song_id}/rights", response_model=RightsResponse, status_code=status.HTTP_201_CREATED)
def accept_song_rights(song_id: int, payload: RightsAcceptance, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    owned_song(db, song_id, user)
    rights = db.scalar(select(SongRights).where(SongRights.song_id == song_id))
    values = payload.model_dump()
    if rights:
        for key, value in values.items():
            setattr(rights, key, value)
        rights.accepted_by = user.id
        rights.accepted_at = datetime.now(timezone.utc)
    else:
        rights = SongRights(song_id=song_id, accepted_by=user.id, accepted_at=datetime.now(timezone.utc), **values)
        db.add(rights)
    accepted_at = datetime.now(timezone.utc)
    rights.accepted_at = accepted_at
    db.add(SongRightsHistory(
        song_id=song_id,
        accepted_by=user.id,
        owner_confirmation=values["owner_confirmation"],
        distribution_permission=values["distribution_permission"],
        samples_cleared=values["samples_cleared"],
        beats_licensed=values["beats_licensed"],
        contract_version=values["contract_version"],
        accepted_at=accepted_at,
    ))
    db.commit()
    db.refresh(rights)
    return rights


@router.get("/{song_id}/rights/history")
def list_song_rights_history(song_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    owned_song(db, song_id, user)
    rows = db.scalars(
        select(SongRightsHistory)
        .where(SongRightsHistory.song_id == song_id)
        .order_by(SongRightsHistory.accepted_at.desc(), SongRightsHistory.id.desc())
    ).all()
    return [{
        "id": row.id,
        "song_id": row.song_id,
        "accepted_by": row.accepted_by,
        "owner_confirmation": row.owner_confirmation,
        "distribution_permission": row.distribution_permission,
        "samples_cleared": row.samples_cleared,
        "beats_licensed": row.beats_licensed,
        "contract_version": row.contract_version,
        "accepted_at": row.accepted_at,
    } for row in rows]


@router.get("/{song_id}/rights", response_model=RightsResponse)
def get_song_rights(song_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    owned_song(db, song_id, user)
    rights = db.scalar(select(SongRights).where(SongRights.song_id == song_id))
    if not rights:
        raise HTTPException(status_code=404, detail="Bu şarkı için telif beyanı henüz verilmemiş.")
    return rights

@router.get("/{song_id}/metadata/versions")
def list_metadata_versions(song_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    owned_song(db, song_id, user)
    versions = db.scalars(select(MetadataVersion).where(MetadataVersion.song_id == song_id).order_by(MetadataVersion.version_number.desc()))
    return [{"version": item.version_number, "snapshot": item.snapshot, "created_at": item.created_at} for item in versions]

@router.get("/{song_id}/metadata/validate")
def validate_song_metadata(song_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    song = owned_song(db, song_id, user)
    audio = db.scalar(select(SongAsset).where(SongAsset.song_id == song_id, SongAsset.kind == "audio"))
    cover = db.scalar(select(SongAsset).where(SongAsset.song_id == song_id, SongAsset.kind == "cover"))
    rights = db.scalar(select(SongRights).where(SongRights.song_id == song_id))
    checks = {
        "title": bool(song.title.strip()),
        "genre": bool(song.genre),
        "language": bool(song.language),
        "release_date": song.release_date is not None,
        "composer": bool(song.composer),
        "lyricist": bool(song.lyricist),
        "producer": bool(song.producer),
        "label": bool(song.label),
        "copyright_owner": bool(song.copyright_owner),
        "phonogram_copyright": bool(song.phonogram_copyright),
        "copyright_notice": bool(song.copyright_notice),
        "audio_file": audio is not None,
        "cover_artwork": cover is not None,
        "rights_declaration": rights is not None,
    }
    missing = [key for key, valid in checks.items() if not valid]
    return {"valid": not missing, "ready_for_distribution_review": not missing, "checks": checks, "missing_fields": missing, "note": "Bu kontrol ön doğrulamadır; platform ve dağıtım ortağı kurallarının ayrıca kontrol edilmesi gerekir."}

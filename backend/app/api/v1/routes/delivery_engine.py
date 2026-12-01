from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.artist import Artist
from app.models.album import Album
from app.models.distribution_request import DistributionRequest
from app.models.distribution_item import DistributionItem
from app.models.platform import Platform
from app.models.song import Song
from app.models.song_asset import SongAsset
from app.models.song_rights import SongRights
from app.models.song_contributor import SongContributor
from app.models.user import User
from app.core.config import settings
from app.services.ddex_ern import build_ern_draft

router = APIRouter()

REQUIRED_METADATA = (
    "genre", "language", "release_date", "composer", "lyricist", "producer",
    "label", "copyright_owner", "phonogram_copyright", "copyright_notice",
)

def _owned_song(db: Session, song_id: int, user: User) -> Song:
    song = db.scalar(select(Song).join(Artist).where(Song.id == song_id, Artist.user_id == user.id))
    if song is None:
        raise HTTPException(status_code=404, detail="Şarkı bulunamadı.")
    return song

def _readiness(db: Session, song: Song) -> dict:
    assets = db.scalars(select(SongAsset).where(SongAsset.song_id == song.id)).all()
    by_kind = {asset.kind: asset for asset in assets}
    rights = db.scalar(select(SongRights).where(SongRights.song_id == song.id))
    contributors = db.scalars(select(SongContributor).where(SongContributor.song_id == song.id).order_by(SongContributor.sort_order, SongContributor.id)).all()
    missing = [field for field in REQUIRED_METADATA if not getattr(song, field, None)]
    warnings = []
    errors = []
    audio = by_kind.get("audio")
    cover = by_kind.get("cover")
    if audio is None:
        missing.append("audio_file")
    else:
        if not audio.mime_type.startswith("audio/") or audio.size_bytes <= 0:
            errors.append("Ses dosyası türü veya dosya boyutu geçersiz.")
        if not audio.duration_seconds:
            warnings.append("Ses süresi dosya analizinden doğrulanamadı.")
        if audio.sample_rate and audio.sample_rate < 44100:
            warnings.append("Master örnekleme hızı 44.1 kHz altında.")
    if cover is None:
        missing.append("cover_artwork")
    else:
        if cover.width and cover.width < settings.min_cover_dimension:
            errors.append(f"Kapak görseli en az {settings.min_cover_dimension}×{settings.min_cover_dimension} piksel olmalı.")
        if cover.width and cover.height and cover.width != cover.height:
            errors.append("Kapak görseli kare formatta olmalı.")
    if not contributors:
        warnings.append("Katkıcı kredileri eklenmedi; uygulanacak DDEX yayın profiline göre katkıcı bilgileri gerekebilir.")
    if rights is None:
        missing.append("rights_declaration")
    elif not all((rights.owner_confirmation, rights.distribution_permission, rights.samples_cleared, rights.beats_licensed)):
        errors.append("Telif ve lisans beyanlarının tamamı onaylanmalı.")
    if song.release_date and song.release_date < date.today():
        warnings.append("Yayın tarihi geçmiş; yeniden planlamayı kontrol et.")
    if not song.isrc:
        warnings.append("ISRC atanmadı. Hak sahibi/üretici koduna göre yetkili biçimde atanmalı.")
    return {
        "song_id": song.id,
        "title": song.title,
        "ready": not missing and not errors,
        "status": "ready_for_internal_review" if not missing and not errors else "needs_changes",
        "missing_fields": sorted(set(missing)),
        "errors": errors,
        "warnings": warnings,
        "contributors": [{"name": item.name, "role": item.role, "sequence_number": index} for index, item in enumerate(contributors, start=1)],
        "assets": {
            "audio": None if audio is None else {
                "filename": audio.original_filename, "mime_type": audio.mime_type,
                "size_bytes": audio.size_bytes, "sha256": audio.sha256,
                "duration_seconds": audio.duration_seconds, "sample_rate": audio.sample_rate,
                "channels": audio.channels, "bitrate": audio.bitrate,
            },
            "cover": None if cover is None else {
                "filename": cover.original_filename, "mime_type": cover.mime_type,
                "size_bytes": cover.size_bytes, "sha256": cover.sha256,
                "width": cover.width, "height": cover.height,
            },
        },
    }

@router.get("/songs/{song_id}/readiness")
def get_release_readiness(song_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    song = _owned_song(db, song_id, user)
    return _readiness(db, song)

@router.get("/songs/{song_id}/routenote-package")
def download_routenote_package(song_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Download a personal RouteNote handoff ZIP; never submits externally."""
    song = _owned_song(db, song_id, user)
    readiness = _readiness(db, song)
    if not readiness["ready"]:
        raise HTTPException(status_code=409, detail={
            "message": "RouteNote paketi hazırlanamadı; yayın kontrolü tamamlanmadı.",
            "readiness": readiness,
        })
    assets = db.scalars(select(SongAsset).where(SongAsset.song_id == song.id)).all()
    by_kind = {asset.kind: asset for asset in assets}
    artist = db.get(Artist, song.artist_id)
    contributors = db.scalars(
        select(SongContributor).where(SongContributor.song_id == song.id)
        .order_by(SongContributor.sort_order, SongContributor.id)
    ).all()
    from app.services.routenote_package import build_routenote_package
    package = build_routenote_package(
        song=song, artist=artist, audio=by_kind["audio"], cover=by_kind["cover"],
        contributors=contributors,
    )
    safe_title = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in song.title).strip("_")[:80] or "release"
    return Response(
        content=package,
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="NOKTASIZ-{safe_title}-RouteNote.zip"',
            "X-NOKTASIZ-External-Delivery": "false",
            "X-NOKTASIZ-Package-Status": "prepared-not-submitted",
        },
    )


@router.get("/requests/{request_id}/package")
def get_distribution_package(request_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    request = db.scalar(select(DistributionRequest).where(
        DistributionRequest.id == request_id, DistributionRequest.user_id == user.id
    ))
    if request is None:
        raise HTTPException(status_code=404, detail="Dağıtım talebi bulunamadı.")
    song = _owned_song(db, request.song_id, user)
    readiness = _readiness(db, song)
    if not readiness["ready"]:
        raise HTTPException(status_code=409, detail={
            "message": "Dağıtım paketi hazırlanamadı; yayın kontrolünden geçmedi.",
            "readiness": readiness,
        })
    platforms = db.scalars(
        select(Platform).join(DistributionItem, DistributionItem.platform_id == Platform.id)
        .where(DistributionItem.request_id == request.id).order_by(Platform.id)
    ).all()
    artist = db.get(Artist, song.artist_id)
    contributors = db.scalars(select(SongContributor).where(SongContributor.song_id == song.id).order_by(SongContributor.sort_order, SongContributor.id)).all()
    return {
        "package_type": "noktasiz_internal_delivery_manifest",
        "package_version": "1.0",
        "created_for_request": request.id,
        "external_delivery": False,
        "platform_submission_status": "not_submitted",
        "release": {
            "title": song.title, "alternate_title": song.alternate_title,
            "release_type": song.release_type, "release_date": song.release_date.isoformat() if song.release_date else None,
            "original_release_date": song.original_release_date.isoformat() if song.original_release_date else None,
            "genre": song.genre, "subgenre": song.subgenre, "language": song.language,
            "composer": song.composer, "lyricist": song.lyricist, "producer": song.producer,
            "label": song.label, "copyright_owner": song.copyright_owner,
            "phonogram_copyright": song.phonogram_copyright, "copyright_notice": song.copyright_notice,
            "isrc": song.isrc, "explicit": song.explicit,
        },
        "artist": {"stage_name": artist.stage_name},
        "contributors": [{"name": item.name, "role": item.role, "sort_order": item.sort_order} for item in contributors],
        "target_platforms": [{"code": p.code, "name": p.name} for p in platforms],
        "assets": readiness["assets"],
        "rights_declaration": "recorded_in_noktasiz",
        "readiness": {"ready": True, "warnings": readiness["warnings"]},
        "ddex": {
            "target_standard": "ERN 4.3.2",
            "release_profile": "2.3.1",
            "message_generated": False,
            "schema_validated": False,
            "note": "Bu çıktı DDEX ERN mesajı değildir. İç sistem metadata manifestidir; DDEX Implementation Licence, doğru profil/XSD eşlemesi ve conformance testleri tamamlanmadan ERN olarak sunulamaz.",
        },
    }


@router.get("/requests/{request_id}/ddex-ern")
def download_ddex_ern_draft(
    request_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Download an internal ERN XML draft; this is not a DSP submission."""
    request = db.scalar(select(DistributionRequest).where(
        DistributionRequest.id == request_id,
        DistributionRequest.user_id == user.id,
    ))
    if request is None:
        raise HTTPException(status_code=404, detail="Dağıtım talebi bulunamadı.")

    song = _owned_song(db, request.song_id, user)
    readiness = _readiness(db, song)
    if not readiness["ready"]:
        raise HTTPException(status_code=409, detail={
            "message": "DDEX taslağı hazırlanamadı; yayın hazırlık kontrolü başarısız.",
            "readiness": readiness,
        })

    artist = db.get(Artist, song.artist_id)
    album = db.get(Album, song.album_id) if song.album_id else None
    assets = db.scalars(select(SongAsset).where(SongAsset.song_id == song.id)).all()
    contributors = db.scalars(select(SongContributor).where(SongContributor.song_id == song.id).order_by(SongContributor.sort_order, SongContributor.id)).all()
    by_kind = {asset.kind: asset for asset in assets}
    xml = build_ern_draft(
        song=song,
        artist=artist,
        album=album,
        audio=by_kind.get("audio"),
        cover=by_kind.get("cover"),
        message_id=f"noktasiz-request-{request.id}-song-{song.id}",
        contributors=contributors,
    )
    return Response(
        content=xml,
        media_type="application/xml",
        headers={
            "Content-Disposition": f'attachment; filename="noktasiz-ern-draft-{song.id}.xml"',
            "X-NOKTASIZ-ERN-Status": "internal-draft-not-xsd-validated",
        },
    )

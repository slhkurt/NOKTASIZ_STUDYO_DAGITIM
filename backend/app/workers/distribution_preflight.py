"""Internal distribution preflight worker.

This worker performs metadata/readiness checks and local DDEX XSD validation only.
It never submits content to Spotify, Apple, YouTube, TikTok, Meta or any partner.
"""
from __future__ import annotations

import logging
import time
from datetime import datetime, timedelta, timezone

from sqlalchemy import and_, or_, select
from app.core.config import settings
from app.database.session import SessionLocal
from app.models.album import Album
from app.models.artist import Artist
from app.models.distribution_event import DistributionEvent
from app.models.distribution_job import DistributionJob
from app.models.distribution_item import DistributionItem
from app.models.distribution_request import DistributionRequest
from app.models.song_asset import SongAsset
from app.models.song import Song
from app.models.song_contributor import SongContributor
from app.services.ddex_ern import build_ern_draft
from app.services.ddex_validation import validate_ern_xml
from app.api.v1.routes.delivery_engine import _readiness

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("noktasiz.distribution_preflight")


def process_one_job() -> bool:
    """Atomically claim and process one queued preflight job."""
    with SessionLocal() as db:
        stale_before = datetime.now(timezone.utc) - timedelta(minutes=10)
        job = db.scalar(
            select(DistributionJob)
            .where(or_(
                DistributionJob.status == "queued_for_preflight",
                and_(DistributionJob.status == "processing", DistributionJob.updated_at < stale_before),
            ))
            .order_by(DistributionJob.created_at.asc(), DistributionJob.id.asc())
            .with_for_update(skip_locked=True)
            .limit(1)
        )
        if job is None:
            return False
        if job.attempt_count >= job.max_attempts:
            _finish(db, job, "worker_error", "İş azami deneme sayısına ulaştı; manuel inceleme gerekiyor.", {"external_delivery": False})
            return True
        job.status = "processing"
        job.attempt_count += 1
        job.last_error = None
        job.updated_at = datetime.now(timezone.utc)
        job_id = job.id
        db.commit()

    with SessionLocal() as db:
        job = db.get(DistributionJob, job_id)
        if job is None:
            return True
        request = db.get(DistributionRequest, job.request_id)
        song = db.get(Song, request.song_id) if request else None
        if request is None or song is None:
            _finish(db, job, "worker_error", "Dağıtım talebi veya şarkı kaydı bulunamadı.", {"external_delivery": False})
            return True

        readiness = _readiness(db, song)
        if not readiness["ready"]:
            _finish(
                db, job, "blocked_metadata",
                "Yayın uygunluk kontrolü başarısız: " + "; ".join(readiness["missing_fields"] + readiness["errors"]),
                {"readiness": readiness, "external_delivery": False},
            )
            return True

        artist = db.get(Artist, song.artist_id)
        album = db.get(Album, song.album_id) if song.album_id else None
        assets = db.scalars(select(SongAsset).where(SongAsset.song_id == song.id)).all()
        contributors = db.scalars(select(SongContributor).where(SongContributor.song_id == song.id).order_by(SongContributor.sort_order, SongContributor.id)).all()
        by_kind = {asset.kind: asset for asset in assets}
        xml = build_ern_draft(
            song=song, artist=artist, album=album,
            audio=by_kind.get("audio"), cover=by_kind.get("cover"),
            message_id=f"noktasiz-job-{job.id}-request-{request.id}",
            avs_version_id=settings.ddex_ern_avs_version,
            contributors=contributors,
        )
        result = validate_ern_xml(xml, settings.ddex_ern_xsd_path)
        if result["status"] == "schema_not_configured" or result["status"] == "schema_file_missing":
            status = "blocked_schema_missing"
        elif result["status"] == "xsd_valid":
            status = "xsd_valid_pending_profile_review"
        else:
            status = "xsd_validation_failed"
        summary = "; ".join(result["errors"]) if result["errors"] else None
        details = {
            "validation": result,
            "schema_version": settings.ddex_ern_schema_version,
            "external_delivery": False,
            "profile_conformance_checked": False,
        }
        message = (
            "ERN XML yerel XSD doğrulamasından geçti; profil ve manuel hak kontrolü bekliyor."
            if status == "xsd_valid_pending_profile_review"
            else (summary or "DDEX XSD doğrulaması tamamlanamadı.")
        )
        _finish(db, job, status, message, details, error=summary)
        return True


def _finish(db, job, status: str, message: str, details: dict, error: str | None = None) -> None:
    job.status = status
    job.last_error = error
    job.updated_at = datetime.now(timezone.utc)
    item = db.get(DistributionItem, job.item_id)
    if item is not None:
        item.status = status
        item.message = message[:500]
    db.add(DistributionEvent(
        request_id=job.request_id,
        item_id=job.item_id,
        event_type="preflight_" + status,
        message=message[:500],
        details=details,
    ))
    db.commit()
    logger.info("Distribution job %s completed with status %s", job.id, status)


def run_forever(poll_seconds: float = 5.0) -> None:
    logger.info("Internal distribution preflight worker started; external delivery is disabled.")
    while True:
        try:
            processed = process_one_job()
            if not processed:
                time.sleep(poll_seconds)
        except KeyboardInterrupt:
            logger.info("Worker shutdown requested.")
            break
        except Exception:
            logger.exception("Unhandled preflight worker error")
            time.sleep(poll_seconds)


if __name__ == "__main__":
    run_forever()

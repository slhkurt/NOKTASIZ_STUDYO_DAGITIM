from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core.config import settings
from app.database.session import get_db
from app.models.distribution_event import DistributionEvent
from app.models.distribution_job import DistributionJob
from app.models.distribution_request import DistributionRequest
from app.models.user import User

router = APIRouter()


@router.get("/ddex/schema-status")
def get_ddex_schema_status(user: User = Depends(get_current_user)):
    from pathlib import Path
    configured = bool(settings.ddex_ern_xsd_path)
    exists = bool(configured and Path(settings.ddex_ern_xsd_path).is_file())
    return {
        "standard": "DDEX ERN",
        "schema_version": settings.ddex_ern_schema_version,
        "avs_version_id": settings.ddex_ern_avs_version,
        "schema_configured": configured,
        "schema_file_available": exists,
        "offline_validation_enabled": exists,
        "profile_conformance_checked": False,
        "external_delivery_enabled": False,
        "note": "XSD doğrulaması yalnızca yerel şema dosyası mevcutsa yapılır. XSD geçerliliği yayın profili, haklar veya DSP kabulü anlamına gelmez.",
    }


@router.get("/requests/{request_id}/jobs")
def list_distribution_jobs(request_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    request = db.scalar(select(DistributionRequest).where(
        DistributionRequest.id == request_id, DistributionRequest.user_id == user.id
    ))
    if request is None:
        raise HTTPException(status_code=404, detail="Dağıtım talebi bulunamadı.")
    jobs = db.scalars(select(DistributionJob).where(
        DistributionJob.request_id == request.id
    ).order_by(DistributionJob.created_at.asc())).all()
    return [{
        "id": job.id, "request_id": job.request_id, "item_id": job.item_id,
        "status": job.status, "attempt_count": job.attempt_count,
        "max_attempts": job.max_attempts, "next_attempt_at": job.next_attempt_at,
        "last_error": job.last_error, "created_at": job.created_at,
        "updated_at": job.updated_at,
        "external_delivery_enabled": False,
        "note": (
            "XSD doğrulandı; DDEX yayın profili ve manuel inceleme bekliyor."
            if job.status == "xsd_valid_pending_profile_review"
            else "İç ön kontrol kuyruğudur; harici platforma otomatik gönderim yapılmaz."
        )
    } for job in jobs]


@router.post("/requests/{request_id}/jobs/{job_id}/requeue")
def requeue_distribution_job(request_id: int, job_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    request = db.scalar(select(DistributionRequest).where(
        DistributionRequest.id == request_id, DistributionRequest.user_id == user.id
    ))
    if request is None:
        raise HTTPException(status_code=404, detail="Dağıtım talebi bulunamadı.")
    job = db.scalar(select(DistributionJob).where(
        DistributionJob.id == job_id,
        DistributionJob.request_id == request.id,
    ))
    if job is None:
        raise HTTPException(status_code=404, detail="Dağıtım işi bulunamadı.")
    allowed = {"blocked_metadata", "blocked_schema_missing", "xsd_validation_failed", "worker_error"}
    if job.status not in allowed:
        raise HTTPException(status_code=409, detail="Bu iş mevcut durumundan yeniden kuyruğa alınamaz.")
    previous_status = job.status
    job.status = "queued_for_preflight"
    job.last_error = None
    job.attempt_count = 0
    job.next_attempt_at = None
    job.updated_at = datetime.now(timezone.utc)
    db.add(DistributionEvent(
        request_id=request.id, item_id=job.item_id,
        event_type="preflight_requeued",
        message="İç ön kontrol işi sanatçı tarafından yeniden kuyruğa alındı.",
        details={"previous_status": previous_status, "external_delivery": False},
    ))
    db.commit()
    return {"id": job.id, "status": job.status, "external_delivery_enabled": False}

"""Read-only operational overview for explicitly provisioned administrators."""
import os
import shutil
import time
from pathlib import Path

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_admin_user
from app.core.config import settings
from app.database.session import get_db
from app.models.distribution_event import DistributionEvent
from app.models.distribution_job import DistributionJob
from app.models.distribution_request import DistributionRequest
from app.models.metric_import_job import MetricImportJob
from app.models.user import User

router = APIRouter()


def _storage_overview(path: str) -> dict:
    target = Path(path)
    try:
        usage = shutil.disk_usage(target if target.exists() else target.parent)
        exists = target.exists()
        return {
            "available": exists,
            "used_bytes": usage.used,
            "free_bytes": usage.free,
            "total_bytes": usage.total,
            "used_percent": round((usage.used / usage.total) * 100, 1) if usage.total else 0,
        }
    except OSError:
        return {"available": False, "used_bytes": None, "free_bytes": None, "total_bytes": None, "used_percent": None}


def _backup_overview(path: str, max_age_seconds: int, now: float | None = None) -> dict:
    directory = Path(path)
    if not directory.is_dir():
        return {"status": "not_mounted", "age_seconds": None, "hmac_sidecar_present": False}
    candidates = sorted(directory.glob("noktasiz-*.tar.gz.enc"), key=lambda item: item.stat().st_mtime, reverse=True)
    complete = [item for item in candidates if item.is_file() and item.with_name(item.name + ".hmac").is_file()]
    if not complete:
        return {"status": "missing", "age_seconds": None, "hmac_sidecar_present": False}
    latest = complete[0]
    age = max(0, int((time.time() if now is None else now) - latest.stat().st_mtime))
    return {
        "status": "present" if age <= max_age_seconds else "stale",
        "age_seconds": age,
        "size_bytes": latest.stat().st_size,
        "hmac_sidecar_present": True,
        "integrity": "not_checked_by_api",
    }


@router.get("/overview")
def operations_overview(
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    db.execute(select(1))
    queue_rows = db.execute(
        select(DistributionJob.status, func.count(DistributionJob.id))
        .group_by(DistributionJob.status)
    ).all()
    queue = {status: count for status, count in queue_rows}
    failed_jobs = db.scalars(
        select(DistributionJob)
        .where(DistributionJob.status.in_({"failed", "dead_letter", "permanently_failed"}))
        .order_by(DistributionJob.updated_at.desc(), DistributionJob.id.desc())
        .limit(10)
    ).all()
    recent_events = db.scalars(
        select(DistributionEvent)
        .order_by(DistributionEvent.created_at.desc(), DistributionEvent.id.desc())
        .limit(10)
    ).all()
    failed_imports = db.scalar(
        select(func.count(MetricImportJob.id)).where(MetricImportJob.status == "failed")
    ) or 0
    request_counts = db.execute(
        select(DistributionRequest.status, func.count(DistributionRequest.id))
        .group_by(DistributionRequest.status)
    ).all()
    return {
        "status": "operational",
        "checked_at_epoch": int(time.time()),
        "services": {"api": "operational", "database": "connected"},
        "storage": {"media": _storage_overview(settings.media_storage_path)},
        "backups": _backup_overview(os.getenv("BACKUP_DIR", "/backups"), int(os.getenv("BACKUP_MAX_AGE_SECONDS", "129600"))),
        "distribution": {
            "jobs_by_status": queue,
            "total_jobs": sum(queue.values()),
            "failed_jobs": [
                {"id": job.id, "status": job.status, "attempt_count": job.attempt_count, "updated_at": job.updated_at}
                for job in failed_jobs
            ],
            "requests_by_status": {status: count for status, count in request_counts},
        },
        "imports": {"failed_jobs": int(failed_imports)},
        "recent_events": [
            {"id": event.id, "request_id": event.request_id, "event_type": event.event_type, "created_at": event.created_at}
            for event in recent_events
        ],
        "notes": [
            "Backup presence and age are observed from the read-only backup volume; cryptographic verification remains the backup container healthcheck's responsibility.",
            "Distribution queue counts describe internal processing only and do not prove delivery to a DSP.",
            "Worker heartbeat and external alert delivery are not configured in this release.",
        ],
    }

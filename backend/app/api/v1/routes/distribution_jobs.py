from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.distribution_job import DistributionJob
from app.models.distribution_request import DistributionRequest
from app.models.user import User

router = APIRouter()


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
        "execution_enabled": False,
        "note": "İç kuyruk kaydıdır; harici platforma otomatik gönderim yapılmaz."
    } for job in jobs]

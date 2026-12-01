from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.core.config import settings
from app.database.session import get_db
from app.models.user import User

router = APIRouter()

@router.get("/status")
def system_status(db: Session = Depends(get_db)):
    user_count = db.scalar(select(func.count(User.id))) or 0
    registration_enabled = not settings.single_user_mode or user_count == 0
    return {
        "status": "operational",
        "environment": settings.app_env,
        "single_user_mode": settings.single_user_mode,
        "registration_enabled": registration_enabled,
    }

@router.get("/version")
def system_version():
    return {"name": settings.app_name, "version": settings.app_version}

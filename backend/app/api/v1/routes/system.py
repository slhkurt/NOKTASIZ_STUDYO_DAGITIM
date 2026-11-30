from fastapi import APIRouter
from app.core.config import settings

router = APIRouter()

@router.get("/status")
def system_status():
    return {"status": "operational", "environment": settings.app_env}

@router.get("/version")
def system_version():
    return {"name": settings.app_name, "version": settings.app_version}

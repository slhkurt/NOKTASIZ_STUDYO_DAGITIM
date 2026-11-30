from fastapi import APIRouter
from app.api.v1.routes import health, system

api_router = APIRouter()
api_router.include_router(health.router, tags=["Health"])
api_router.include_router(system.router, prefix="/system", tags=["System"])

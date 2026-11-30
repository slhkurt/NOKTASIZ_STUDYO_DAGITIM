import logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.api.v1.router import api_router
from app.core.config import settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("noktasiz")
app = FastAPI(\n    title=settings.app_name,\n    version=settings.app_version,\n    description="NOKTASIZ STÜDYO API",\n    docs_url=None if settings.app_env == "production" else "/docs",\n    redoc_url=None if settings.app_env == "production" else "/redoc",\n    openapi_url=None if settings.app_env == "production" else "/openapi.json",\n)

@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s", request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Beklenmeyen bir sunucu hatası oluştu."})

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(api_router, prefix=settings.api_v1_prefix)

@app.get("/", tags=["Root"])
def root():
    return {"service": settings.app_name, "docs": None if settings.app_env == "production" else "/docs"}

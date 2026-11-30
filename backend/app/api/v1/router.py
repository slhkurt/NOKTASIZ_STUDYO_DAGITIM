from fastapi import APIRouter
from app.api.v1.routes import analytics, artists, auth, dashboard, distribution, delivery_engine, distribution_jobs, identifiers, health, profiles, royalty_invitations, seo, smart_links, songs, system, uploads

api_router = APIRouter()
api_router.include_router(health.router, tags=["Health"])
api_router.include_router(system.router, prefix="/system", tags=["System"])
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(artists.router, prefix="/artists", tags=["Artists"])
api_router.include_router(songs.router, prefix="/songs", tags=["Songs"])\napi_router.include_router(royalty_invitations.router, prefix="/royalty-invitations", tags=["Royalty Invitations"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard"])
api_router.include_router(uploads.router, prefix="/uploads", tags=["Uploads"])
api_router.include_router(distribution.router, prefix="/distribution", tags=["Distribution"])
api_router.include_router(delivery_engine.router, prefix="/distribution", tags=["Delivery Engine"])
api_router.include_router(distribution_jobs.router, prefix="/distribution", tags=["Distribution Jobs"])
api_router.include_router(identifiers.router, prefix="/identifiers", tags=["Catalog Identifiers"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])
api_router.include_router(profiles.router, prefix="/profiles", tags=["Artist Profiles"])
api_router.include_router(seo.router, prefix="/seo", tags=["SEO Studio"])
api_router.include_router(smart_links.router, prefix="/smart-links", tags=["Smart Links"])

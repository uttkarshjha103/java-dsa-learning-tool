"""API router aggregator."""

from fastapi import APIRouter

from app.api.v1.endpoints import analysis, feedback, health, reputation, auth, detection, metrics, threat_feed_scheduler, reports, cache, email_plugin, security

api_router = APIRouter(prefix="/api/v1")

# Include endpoint routers
api_router.include_router(auth.router)
api_router.include_router(detection.router)
api_router.include_router(health.router)
api_router.include_router(metrics.router)
api_router.include_router(analysis.router)
api_router.include_router(reputation.router)
api_router.include_router(feedback.router)
api_router.include_router(reports.router)
api_router.include_router(threat_feed_scheduler.router)
api_router.include_router(cache.router)
api_router.include_router(email_plugin.router)
api_router.include_router(security.router, prefix="/security", tags=["security"])

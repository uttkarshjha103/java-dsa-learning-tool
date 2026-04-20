"""Health check endpoints."""

import logging
from typing import Dict, Any

from fastapi import APIRouter, Response, status

from app.services.health_check_service import HealthCheckService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/health", tags=["health"])

# Initialize health check service
health_service = HealthCheckService()


@router.get("")
async def health_check(response: Response) -> Dict[str, Any]:
    """Liveness probe endpoint - checks if service is running.
    
    Used by Kubernetes liveness probe to determine if the pod should be restarted.
    Returns 200 if service is alive, 503 if unhealthy.
    
    Returns:
        Dictionary with overall health status and component details
    """
    result = await health_service.get_health_status()
    
    # Set HTTP status code based on health
    if result["status"] != "healthy":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    
    return result


@router.get("/ready")
async def readiness_check(response: Response) -> Dict[str, Any]:
    """Readiness probe endpoint - checks if service can accept traffic.
    
    Used by Kubernetes readiness probe to determine if the pod should receive traffic.
    Returns 200 if service is ready, 503 if not ready.
    
    Returns:
        Dictionary with readiness status and component details
    """
    result = await health_service.get_readiness_status()
    
    # Set HTTP status code based on readiness
    if result["status"] != "ready":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    
    return result


@router.get("/startup")
async def startup_check(response: Response) -> Dict[str, Any]:
    """Startup probe endpoint - checks if service has finished initialization.
    
    Used by Kubernetes startup probe to determine if the application has started.
    Returns 200 if service is started, 503 if still starting.
    
    Returns:
        Dictionary with startup status and component details
    """
    result = await health_service.get_startup_status()
    
    # Set HTTP status code based on startup status
    if result["status"] != "started":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    
    return result


@router.get("/deep")
async def deep_health_check() -> Dict[str, Any]:
    """Deep health check endpoint with comprehensive diagnostics.
    
    Provides detailed health information for monitoring dashboards and debugging.
    Not used by Kubernetes probes due to higher overhead.
    
    Returns:
        Dictionary with comprehensive health status and diagnostics
    """
    return await health_service.get_deep_health_check()

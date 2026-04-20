"""Threat feed scheduler API endpoints."""

import logging
from typing import Any, Dict

from fastapi import APIRouter, HTTPException, Depends

from app.core.auth_middleware import get_current_user
from app.models.user import TokenData
from app.services.threat_feed_scheduler import get_threat_feed_scheduler

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/threat-feed-scheduler", tags=["threat-feed-scheduler"])


@router.post("/sync")
async def trigger_threat_feed_sync(
    current_user: TokenData = Depends(get_current_user),
) -> Dict[str, Any]:
    """
    Manually trigger threat feed synchronization.

    Returns:
        Dictionary with sync results
    """
    scheduler = get_threat_feed_scheduler()
    if not scheduler:
        raise HTTPException(
            status_code=503,
            detail="Threat feed scheduler is not available",
        )

    try:
        result = await scheduler.sync_all_feeds()
        return {
            "status": "success",
            "data": result,
        }
    except Exception as e:
        logger.error(f"Error triggering threat feed sync: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error triggering threat feed sync: {str(e)}",
        )


@router.get("/health")
async def get_scheduler_health(
    current_user: TokenData = Depends(get_current_user),
) -> Dict[str, Any]:
    """
    Get threat feed scheduler health status.

    Returns:
        Dictionary with scheduler health information
    """
    scheduler = get_threat_feed_scheduler()
    if not scheduler:
        return {
            "status": "unavailable",
            "message": "Threat feed scheduler is not available",
        }

    try:
        health = scheduler.get_health_status()
        return {
            "status": "success",
            "data": health,
        }
    except Exception as e:
        logger.error(f"Error getting scheduler health: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error getting scheduler health: {str(e)}",
        )


@router.get("/statistics")
async def get_sync_statistics(
    current_user: TokenData = Depends(get_current_user),
) -> Dict[str, Any]:
    """
    Get threat feed synchronization statistics.

    Returns:
        Dictionary with sync statistics
    """
    scheduler = get_threat_feed_scheduler()
    if not scheduler:
        raise HTTPException(
            status_code=503,
            detail="Threat feed scheduler is not available",
        )

    try:
        stats = scheduler.get_sync_statistics()
        return {
            "status": "success",
            "data": stats,
        }
    except Exception as e:
        logger.error(f"Error getting sync statistics: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error getting sync statistics: {str(e)}",
        )


@router.post("/intervals")
async def update_sync_intervals(
    misp_interval_hours: int = None,
    otx_interval_hours: int = None,
    current_user: TokenData = Depends(get_current_user),
) -> Dict[str, Any]:
    """
    Update threat feed sync intervals.

    Args:
        misp_interval_hours: New MISP sync interval in hours
        otx_interval_hours: New OTX sync interval in hours

    Returns:
        Dictionary with updated configuration
    """
    scheduler = get_threat_feed_scheduler()
    if not scheduler:
        raise HTTPException(
            status_code=503,
            detail="Threat feed scheduler is not available",
        )

    # Validate intervals
    if misp_interval_hours is not None and misp_interval_hours < 1:
        raise HTTPException(
            status_code=400,
            detail="MISP sync interval must be at least 1 hour",
        )

    if otx_interval_hours is not None and otx_interval_hours < 1:
        raise HTTPException(
            status_code=400,
            detail="OTX sync interval must be at least 1 hour",
        )

    try:
        result = scheduler.update_sync_intervals(
            misp_interval_hours=misp_interval_hours,
            otx_interval_hours=otx_interval_hours,
        )
        return {
            "status": "success",
            "data": result,
        }
    except Exception as e:
        logger.error(f"Error updating sync intervals: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error updating sync intervals: {str(e)}",
        )


@router.post("/pause")
async def pause_scheduler(
    current_user: TokenData = Depends(get_current_user),
) -> Dict[str, Any]:
    """
    Pause the threat feed scheduler.

    Returns:
        Dictionary with status
    """
    scheduler = get_threat_feed_scheduler()
    if not scheduler:
        raise HTTPException(
            status_code=503,
            detail="Threat feed scheduler is not available",
        )

    try:
        await scheduler.pause()
        return {
            "status": "success",
            "message": "Threat feed scheduler paused",
        }
    except Exception as e:
        logger.error(f"Error pausing scheduler: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error pausing scheduler: {str(e)}",
        )


@router.post("/resume")
async def resume_scheduler(
    current_user: TokenData = Depends(get_current_user),
) -> Dict[str, Any]:
    """
    Resume the threat feed scheduler.

    Returns:
        Dictionary with status
    """
    scheduler = get_threat_feed_scheduler()
    if not scheduler:
        raise HTTPException(
            status_code=503,
            detail="Threat feed scheduler is not available",
        )

    try:
        await scheduler.resume()
        return {
            "status": "success",
            "message": "Threat feed scheduler resumed",
        }
    except Exception as e:
        logger.error(f"Error resuming scheduler: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error resuming scheduler: {str(e)}",
        )

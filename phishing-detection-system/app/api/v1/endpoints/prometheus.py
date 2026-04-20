"""Prometheus metrics endpoint."""

import logging
from fastapi import APIRouter, Response

from app.core.prometheus_metrics import get_metrics, get_metrics_content_type

logger = logging.getLogger(__name__)

router = APIRouter(tags=["monitoring"])


@router.get("/metrics")
async def metrics():
    """Expose Prometheus metrics.
    
    Returns:
        Prometheus metrics in text format
    """
    return Response(
        content=get_metrics(),
        media_type=get_metrics_content_type(),
    )

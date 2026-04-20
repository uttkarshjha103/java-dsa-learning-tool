"""Metrics endpoints for Prometheus-compatible metrics collection."""

import logging
from typing import Dict, Any

from fastapi import APIRouter, Depends

from app.core.metrics import get_metrics_collector
from app.core.monitoring import get_performance_monitor

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/metrics", tags=["metrics"])


def format_prometheus_metrics(metrics_data: Dict[str, Any]) -> str:
    """Format metrics data in Prometheus text format.
    
    Args:
        metrics_data: Dictionary of metrics
        
    Returns:
        Prometheus-formatted metrics string
    """
    lines = []
    
    # Add HELP and TYPE comments
    lines.append("# HELP phishing_detection_metrics System metrics for phishing detection")
    lines.append("# TYPE phishing_detection_metrics gauge")
    
    for metric_name, metric_info in metrics_data.items():
        if isinstance(metric_info, dict):
            # Format metric with labels
            if "count" in metric_info:
                lines.append(f"phishing_detection_metric{{name=\"{metric_name}\",type=\"count\"}} {metric_info['count']}")
            if "average" in metric_info:
                lines.append(f"phishing_detection_metric{{name=\"{metric_name}\",type=\"average\"}} {metric_info['average']}")
            if "latest_value" in metric_info:
                lines.append(f"phishing_detection_metric{{name=\"{metric_name}\",type=\"latest\"}} {metric_info['latest_value']}")
    
    return "\n".join(lines) + "\n"


@router.get("")
async def get_metrics() -> Dict[str, Any]:
    """Get system metrics in JSON format.
    
    Returns:
        Dictionary with system metrics
    """
    metrics_collector = get_metrics_collector()
    performance_monitor = get_performance_monitor()
    
    metrics_summary = metrics_collector.get_metrics_summary()
    performance_summary = performance_monitor.get_metrics_summary()
    
    return {
        "timestamp": __import__("datetime").datetime.utcnow().isoformat(),
        "metrics": metrics_summary,
        "performance": performance_summary,
    }


@router.get("/prometheus")
async def get_prometheus_metrics() -> str:
    """Get metrics in Prometheus text format.
    
    Returns:
        Prometheus-formatted metrics string
    """
    metrics_collector = get_metrics_collector()
    metrics_data = metrics_collector.get_metrics_summary()
    
    return format_prometheus_metrics(metrics_data)


@router.get("/performance")
async def get_performance_metrics() -> Dict[str, Any]:
    """Get performance metrics summary.
    
    Returns:
        Dictionary with performance metrics
    """
    performance_monitor = get_performance_monitor()
    
    return {
        "timestamp": __import__("datetime").datetime.utcnow().isoformat(),
        "performance": performance_monitor.get_metrics_summary(),
    }


@router.get("/cache")
async def get_cache_metrics() -> Dict[str, Any]:
    """Get cache hit rate metrics.
    
    Returns:
        Dictionary with cache metrics
    """
    metrics_collector = get_metrics_collector()
    cache_metric = metrics_collector.get_metric("cache_hit_rate")
    
    if cache_metric is None:
        return {
            "timestamp": __import__("datetime").datetime.utcnow().isoformat(),
            "cache_hit_rate": None,
            "message": "No cache metrics available yet",
        }
    
    recent_points = cache_metric.get_recent(minutes=5)
    if not recent_points:
        return {
            "timestamp": __import__("datetime").datetime.utcnow().isoformat(),
            "cache_hit_rate": None,
            "message": "No recent cache metrics",
        }
    
    # Calculate hit rate from recent points
    hit_count = sum(1 for p in recent_points if p.value == 1.0)
    total_count = len(recent_points)
    hit_rate = hit_count / total_count if total_count > 0 else 0.0
    
    return {
        "timestamp": __import__("datetime").datetime.utcnow().isoformat(),
        "cache_hit_rate": hit_rate,
        "total_requests": total_count,
        "cache_hits": hit_count,
        "cache_misses": total_count - hit_count,
    }


@router.get("/errors")
async def get_error_metrics() -> Dict[str, Any]:
    """Get error rate metrics.
    
    Returns:
        Dictionary with error metrics
    """
    metrics_collector = get_metrics_collector()
    error_metric = metrics_collector.get_metric("error_count")
    
    if error_metric is None:
        return {
            "timestamp": __import__("datetime").datetime.utcnow().isoformat(),
            "error_count": 0,
            "error_rate": 0.0,
        }
    
    recent_points = error_metric.get_recent(minutes=5)
    error_count = len(recent_points)
    
    return {
        "timestamp": __import__("datetime").datetime.utcnow().isoformat(),
        "error_count": error_count,
        "recent_errors": [
            {
                "timestamp": p.timestamp.isoformat(),
                "error_type": p.labels.get("error_type", "unknown"),
                "endpoint": p.labels.get("endpoint", "unknown"),
            }
            for p in recent_points[-10:]  # Last 10 errors
        ],
    }


@router.get("/response-times")
async def get_response_time_metrics() -> Dict[str, Any]:
    """Get API response time metrics.
    
    Returns:
        Dictionary with response time metrics
    """
    metrics_collector = get_metrics_collector()
    response_time_metric = metrics_collector.get_metric("api_response_time_ms")
    
    if response_time_metric is None:
        return {
            "timestamp": __import__("datetime").datetime.utcnow().isoformat(),
            "message": "No response time metrics available yet",
        }
    
    recent_points = response_time_metric.get_recent(minutes=5)
    if not recent_points:
        return {
            "timestamp": __import__("datetime").datetime.utcnow().isoformat(),
            "message": "No recent response time metrics",
        }
    
    # Calculate statistics
    times = [p.value for p in recent_points]
    times.sort()
    
    return {
        "timestamp": __import__("datetime").datetime.utcnow().isoformat(),
        "count": len(times),
        "min_ms": min(times),
        "max_ms": max(times),
        "avg_ms": sum(times) / len(times),
        "p50_ms": times[len(times) // 2],
        "p95_ms": times[int(len(times) * 0.95)] if len(times) > 1 else times[0],
        "p99_ms": times[int(len(times) * 0.99)] if len(times) > 1 else times[0],
    }

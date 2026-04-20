"""Prometheus metrics instrumentation for FastAPI application."""

import logging
import time
from typing import Callable

from fastapi import Request, Response
from prometheus_client import (
    Counter,
    Histogram,
    Gauge,
    generate_latest,
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
)
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)

# Create a custom registry for our metrics
REGISTRY = CollectorRegistry()

# Request counter - total requests by method, endpoint, and status
REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
    registry=REGISTRY,
)

# Request duration histogram - response times
REQUEST_DURATION = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "endpoint"],
    buckets=(0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 0.75, 1.0, 2.5, 5.0, 7.5, 10.0),
    registry=REGISTRY,
)

# Requests in progress gauge
REQUESTS_IN_PROGRESS = Gauge(
    "http_requests_in_progress",
    "HTTP requests currently being processed",
    ["method", "endpoint"],
    registry=REGISTRY,
)

# Error counter by type
ERROR_COUNT = Counter(
    "phishing_api_errors_total",
    "Total errors by type",
    ["error_type", "endpoint"],
    registry=REGISTRY,
)

# Cache metrics
CACHE_HITS = Counter(
    "cache_hits_total",
    "Total cache hits",
    ["cache_type"],
    registry=REGISTRY,
)

CACHE_MISSES = Counter(
    "cache_misses_total",
    "Total cache misses",
    ["cache_type"],
    registry=REGISTRY,
)

CACHE_REQUESTS = Counter(
    "cache_requests_total",
    "Total cache requests",
    ["cache_type"],
    registry=REGISTRY,
)

# External API call metrics
EXTERNAL_API_DURATION = Histogram(
    "external_api_call_duration_seconds",
    "External API call duration in seconds",
    ["api_name", "operation"],
    buckets=(0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0),
    registry=REGISTRY,
)

EXTERNAL_API_ERRORS = Counter(
    "external_api_errors_total",
    "Total external API errors",
    ["api_name", "error_type"],
    registry=REGISTRY,
)

# Detection engine metrics
DETECTION_REQUESTS = Counter(
    "detection_requests_total",
    "Total detection requests",
    ["detection_type", "verdict"],
    registry=REGISTRY,
)

DETECTION_DURATION = Histogram(
    "detection_duration_seconds",
    "Detection engine processing duration",
    ["detection_type"],
    buckets=(0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 1.0, 2.0),
    registry=REGISTRY,
)

DETECTION_CONFIDENCE = Histogram(
    "detection_confidence_score",
    "Detection confidence scores",
    ["detection_type", "verdict"],
    buckets=(0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0),
    registry=REGISTRY,
)

# Database metrics
DB_QUERY_DURATION = Histogram(
    "db_query_duration_seconds",
    "Database query duration",
    ["operation", "collection"],
    buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0),
    registry=REGISTRY,
)

DB_ERRORS = Counter(
    "db_errors_total",
    "Total database errors",
    ["operation", "error_type"],
    registry=REGISTRY,
)

# Business metrics
PHISHING_DETECTED = Counter(
    "phishing_detected_total",
    "Total phishing attempts detected",
    ["source", "detection_method"],
    registry=REGISTRY,
)

FALSE_POSITIVES = Counter(
    "false_positives_total",
    "Total false positives reported by users",
    ["detection_type"],
    registry=REGISTRY,
)

USER_FEEDBACK = Counter(
    "user_feedback_total",
    "Total user feedback submissions",
    ["feedback_type"],
    registry=REGISTRY,
)

# System health metrics
COMPONENT_HEALTH = Gauge(
    "component_health_status",
    "Component health status (1=healthy, 0=unhealthy)",
    ["component"],
    registry=REGISTRY,
)


class PrometheusMiddleware(BaseHTTPMiddleware):
    """Middleware for collecting Prometheus metrics."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request and collect metrics.
        
        Args:
            request: HTTP request
            call_next: Next middleware/handler
            
        Returns:
            HTTP response
        """
        # Skip metrics endpoint itself
        if request.url.path == "/metrics":
            return await call_next(request)

        method = request.method
        endpoint = request.url.path

        # Track requests in progress
        REQUESTS_IN_PROGRESS.labels(method=method, endpoint=endpoint).inc()

        start_time = time.time()
        status_code = 500

        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        except Exception as e:
            # Track errors
            error_type = type(e).__name__
            ERROR_COUNT.labels(error_type=error_type, endpoint=endpoint).inc()
            logger.error(f"Request error: {error_type} at {endpoint}")
            raise
        finally:
            # Track request duration
            duration = time.time() - start_time
            REQUEST_DURATION.labels(method=method, endpoint=endpoint).observe(duration)

            # Track request count
            REQUEST_COUNT.labels(
                method=method,
                endpoint=endpoint,
                status=status_code,
            ).inc()

            # Decrement in-progress counter
            REQUESTS_IN_PROGRESS.labels(method=method, endpoint=endpoint).dec()


def track_cache_hit(cache_type: str = "default"):
    """Track a cache hit.
    
    Args:
        cache_type: Type of cache (domain_reputation, url_analysis, etc.)
    """
    CACHE_HITS.labels(cache_type=cache_type).inc()
    CACHE_REQUESTS.labels(cache_type=cache_type).inc()


def track_cache_miss(cache_type: str = "default"):
    """Track a cache miss.
    
    Args:
        cache_type: Type of cache
    """
    CACHE_MISSES.labels(cache_type=cache_type).inc()
    CACHE_REQUESTS.labels(cache_type=cache_type).inc()


def track_external_api_call(api_name: str, operation: str, duration: float, error: str = None):
    """Track external API call metrics.
    
    Args:
        api_name: Name of external API (gemini, misp, otx, etc.)
        operation: Operation performed
        duration: Call duration in seconds
        error: Error type if call failed
    """
    EXTERNAL_API_DURATION.labels(api_name=api_name, operation=operation).observe(duration)
    
    if error:
        EXTERNAL_API_ERRORS.labels(api_name=api_name, error_type=error).inc()


def track_detection(detection_type: str, verdict: str, confidence: float, duration: float):
    """Track detection engine metrics.
    
    Args:
        detection_type: Type of detection (url, email, sms, visual, etc.)
        verdict: Detection verdict (phishing, legitimate, suspicious)
        confidence: Confidence score (0-1)
        duration: Processing duration in seconds
    """
    DETECTION_REQUESTS.labels(detection_type=detection_type, verdict=verdict).inc()
    DETECTION_DURATION.labels(detection_type=detection_type).observe(duration)
    DETECTION_CONFIDENCE.labels(detection_type=detection_type, verdict=verdict).observe(confidence)


def track_db_query(operation: str, collection: str, duration: float, error: str = None):
    """Track database query metrics.
    
    Args:
        operation: Database operation (find, insert, update, delete)
        collection: Collection name
        duration: Query duration in seconds
        error: Error type if query failed
    """
    DB_QUERY_DURATION.labels(operation=operation, collection=collection).observe(duration)
    
    if error:
        DB_ERRORS.labels(operation=operation, error_type=error).inc()


def track_phishing_detection(source: str, detection_method: str):
    """Track phishing detection.
    
    Args:
        source: Source of phishing (url, email, sms)
        detection_method: Method that detected it (nlp, url_analysis, visual, etc.)
    """
    PHISHING_DETECTED.labels(source=source, detection_method=detection_method).inc()


def track_false_positive(detection_type: str):
    """Track false positive report.
    
    Args:
        detection_type: Type of detection that was false positive
    """
    FALSE_POSITIVES.labels(detection_type=detection_type).inc()


def track_user_feedback(feedback_type: str):
    """Track user feedback submission.
    
    Args:
        feedback_type: Type of feedback (false_positive, false_negative, correct)
    """
    USER_FEEDBACK.labels(feedback_type=feedback_type).inc()


def update_component_health(component: str, is_healthy: bool):
    """Update component health status.
    
    Args:
        component: Component name (database, redis, gemini_api, etc.)
        is_healthy: Whether component is healthy
    """
    COMPONENT_HEALTH.labels(component=component).set(1 if is_healthy else 0)


def get_metrics() -> bytes:
    """Get Prometheus metrics in text format.
    
    Returns:
        Metrics in Prometheus text format
    """
    return generate_latest(REGISTRY)


def get_metrics_content_type() -> str:
    """Get content type for Prometheus metrics.
    
    Returns:
        Content type string
    """
    return CONTENT_TYPE_LATEST

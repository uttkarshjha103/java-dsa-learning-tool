"""Performance monitoring and metrics collection utilities."""

import logging
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Dict, Optional, Any

from starlette.middleware.base import BaseHTTPMiddleware
from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


@dataclass
class PerformanceMetrics:
    """Performance metrics for an operation."""

    operation_name: str
    start_time: float
    end_time: Optional[float] = None
    duration_ms: Optional[float] = None
    status: str = "pending"  # pending, success, error
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        """Initialize metadata if not provided."""
        if self.metadata is None:
            self.metadata = {}

    def complete(self, status: str = "success", error_message: Optional[str] = None):
        """Mark operation as complete.
        
        Args:
            status: Operation status (success, error)
            error_message: Error message if status is error
        """
        self.end_time = time.time()
        self.duration_ms = (self.end_time - self.start_time) * 1000
        self.status = status
        self.error_message = error_message

    def to_dict(self) -> Dict[str, Any]:
        """Convert metrics to dictionary.
        
        Returns:
            Dictionary representation of metrics
        """
        return asdict(self)


class PerformanceMonitor:
    """Monitor and track performance metrics."""

    def __init__(self):
        """Initialize performance monitor."""
        self.metrics: Dict[str, list] = {}

    @asynccontextmanager
    async def track(self, operation_name: str, metadata: Optional[Dict[str, Any]] = None):
        """Context manager for tracking operation performance.
        
        Args:
            operation_name: Name of the operation
            metadata: Additional metadata to track
            
        Yields:
            PerformanceMetrics object
        """
        metrics = PerformanceMetrics(
            operation_name=operation_name,
            start_time=time.time(),
            metadata=metadata or {},
        )

        try:
            yield metrics
            metrics.complete(status="success")
        except Exception as e:
            metrics.complete(status="error", error_message=str(e))
            raise
        finally:
            self._record_metrics(metrics)
            self._log_metrics(metrics)

    def _record_metrics(self, metrics: PerformanceMetrics):
        """Record metrics for aggregation.
        
        Args:
            metrics: PerformanceMetrics object
        """
        if metrics.operation_name not in self.metrics:
            self.metrics[metrics.operation_name] = []
        self.metrics[metrics.operation_name].append(metrics)

    def _log_metrics(self, metrics: PerformanceMetrics):
        """Log metrics to structured logger.
        
        Args:
            metrics: PerformanceMetrics object
        """
        log_data = {
            "operation": metrics.operation_name,
            "duration_ms": metrics.duration_ms,
            "status": metrics.status,
            "timestamp": datetime.utcnow().isoformat(),
        }

        if metrics.error_message:
            log_data["error"] = metrics.error_message

        if metrics.metadata:
            log_data["metadata"] = metrics.metadata

        if metrics.status == "success":
            logger.info(f"Operation completed: {metrics.operation_name}", extra=log_data)
        else:
            logger.error(f"Operation failed: {metrics.operation_name}", extra=log_data)

    def get_metrics_summary(self, operation_name: Optional[str] = None) -> Dict[str, Any]:
        """Get summary of recorded metrics.
        
        Args:
            operation_name: Specific operation to summarize (None for all)
            
        Returns:
            Dictionary with metrics summary
        """
        if operation_name:
            return self._summarize_operation(operation_name)
        
        summary = {}
        for op_name in self.metrics:
            summary[op_name] = self._summarize_operation(op_name)
        return summary

    def _summarize_operation(self, operation_name: str) -> Dict[str, Any]:
        """Summarize metrics for a specific operation.
        
        Args:
            operation_name: Name of operation
            
        Returns:
            Dictionary with summary statistics
        """
        if operation_name not in self.metrics:
            return {}

        metrics_list = self.metrics[operation_name]
        durations = [m.duration_ms for m in metrics_list if m.duration_ms is not None]
        
        if not durations:
            return {}

        durations.sort()
        count = len(durations)
        success_count = sum(1 for m in metrics_list if m.status == "success")
        error_count = sum(1 for m in metrics_list if m.status == "error")

        return {
            "operation": operation_name,
            "count": count,
            "success_count": success_count,
            "error_count": error_count,
            "error_rate": error_count / count if count > 0 else 0,
            "min_ms": min(durations),
            "max_ms": max(durations),
            "avg_ms": sum(durations) / count,
            "p50_ms": durations[count // 2],
            "p95_ms": durations[int(count * 0.95)] if count > 1 else durations[0],
            "p99_ms": durations[int(count * 0.99)] if count > 1 else durations[0],
        }

    def clear_metrics(self, operation_name: Optional[str] = None):
        """Clear recorded metrics.
        
        Args:
            operation_name: Specific operation to clear (None for all)
        """
        if operation_name:
            if operation_name in self.metrics:
                del self.metrics[operation_name]
        else:
            self.metrics.clear()


# Global performance monitor instance
_performance_monitor: Optional[PerformanceMonitor] = None


def get_performance_monitor() -> PerformanceMonitor:
    """Get global performance monitor instance.
    
    Returns:
        PerformanceMonitor instance
    """
    global _performance_monitor
    if _performance_monitor is None:
        _performance_monitor = PerformanceMonitor()
    return _performance_monitor


class ResponseTimeMiddleware(BaseHTTPMiddleware):
    """Middleware for tracking API response times."""

    async def dispatch(self, request, call_next):
        """Track response time for request.
        
        Args:
            request: HTTP request
            call_next: Next middleware/handler
            
        Returns:
            HTTP response
        """
        start_time = time.time()
        
        try:
            response = await call_next(request)
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            logger.error(
                f"Request failed: {request.method} {request.url.path}",
                extra={
                    "method": request.method,
                    "path": request.url.path,
                    "duration_ms": duration_ms,
                    "error": str(e),
                },
            )
            raise

        duration_ms = (time.time() - start_time) * 1000
        
        # Log response time
        logger.info(
            f"Request completed: {request.method} {request.url.path}",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            },
        )

        # Add response time header
        response.headers["X-Response-Time"] = str(duration_ms)

        return response

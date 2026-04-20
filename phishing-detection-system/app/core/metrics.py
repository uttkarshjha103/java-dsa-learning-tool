"""Metrics collection for key operations."""

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any

from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


@dataclass
class MetricPoint:
    """Single metric data point."""

    timestamp: datetime
    value: float
    labels: Dict[str, str] = field(default_factory=dict)


@dataclass
class MetricAggregate:
    """Aggregated metric data."""

    name: str
    points: List[MetricPoint] = field(default_factory=list)
    
    def add_point(self, value: float, labels: Optional[Dict[str, str]] = None):
        """Add a metric point.
        
        Args:
            value: Metric value
            labels: Optional labels for the metric
        """
        self.points.append(
            MetricPoint(
                timestamp=datetime.utcnow(),
                value=value,
                labels=labels or {},
            )
        )

    def get_recent(self, minutes: int = 5) -> List[MetricPoint]:
        """Get recent metric points.
        
        Args:
            minutes: Number of minutes to look back
            
        Returns:
            List of recent metric points
        """
        cutoff = datetime.utcnow() - timedelta(minutes=minutes)
        return [p for p in self.points if p.timestamp >= cutoff]

    def get_average(self, minutes: int = 5) -> float:
        """Get average metric value over time period.
        
        Args:
            minutes: Number of minutes to average over
            
        Returns:
            Average value
        """
        recent = self.get_recent(minutes)
        if not recent:
            return 0.0
        return sum(p.value for p in recent) / len(recent)


class MetricsCollector:
    """Collect and aggregate metrics for system operations."""

    def __init__(self):
        """Initialize metrics collector."""
        self.metrics: Dict[str, MetricAggregate] = {}

    def record_metric(
        self,
        name: str,
        value: float,
        labels: Optional[Dict[str, str]] = None,
    ):
        """Record a metric value.
        
        Args:
            name: Metric name
            value: Metric value
            labels: Optional labels for the metric
        """
        if name not in self.metrics:
            self.metrics[name] = MetricAggregate(name=name)
        
        self.metrics[name].add_point(value, labels)
        
        logger.debug(
            f"Metric recorded: {name}={value}",
            extra={
                "metric_name": name,
                "metric_value": value,
                "labels": labels or {},
            },
        )

    def record_response_time(self, endpoint: str, duration_ms: float):
        """Record API response time.
        
        Args:
            endpoint: API endpoint
            duration_ms: Response time in milliseconds
        """
        self.record_metric(
            "api_response_time_ms",
            duration_ms,
            labels={"endpoint": endpoint},
        )

    def record_cache_hit(self, cache_type: str, hit: bool):
        """Record cache hit/miss.
        
        Args:
            cache_type: Type of cache (domain_reputation, analysis_results, etc.)
            hit: Whether it was a cache hit
        """
        value = 1.0 if hit else 0.0
        self.record_metric(
            "cache_hit_rate",
            value,
            labels={"cache_type": cache_type},
        )

    def record_detection_result(
        self,
        engine: str,
        verdict: str,
        confidence: float,
    ):
        """Record detection engine result.
        
        Args:
            engine: Detection engine name
            verdict: Detection verdict (PHISHING, LEGITIMATE, SUSPICIOUS)
            confidence: Confidence score (0-1)
        """
        self.record_metric(
            "detection_confidence",
            confidence,
            labels={"engine": engine, "verdict": verdict},
        )

    def record_error(self, error_type: str, endpoint: Optional[str] = None):
        """Record error occurrence.
        
        Args:
            error_type: Type of error
            endpoint: Optional endpoint where error occurred
        """
        labels = {"error_type": error_type}
        if endpoint:
            labels["endpoint"] = endpoint
        
        self.record_metric("error_count", 1.0, labels=labels)

    def record_database_query(self, query_type: str, duration_ms: float):
        """Record database query performance.
        
        Args:
            query_type: Type of query (find, insert, update, delete)
            duration_ms: Query duration in milliseconds
        """
        self.record_metric(
            "database_query_time_ms",
            duration_ms,
            labels={"query_type": query_type},
        )

    def record_external_api_call(self, api_name: str, duration_ms: float, success: bool):
        """Record external API call.
        
        Args:
            api_name: Name of external API
            duration_ms: Call duration in milliseconds
            success: Whether call was successful
        """
        self.record_metric(
            "external_api_call_time_ms",
            duration_ms,
            labels={"api": api_name, "success": str(success)},
        )

    def get_metric(self, name: str) -> Optional[MetricAggregate]:
        """Get metric by name.
        
        Args:
            name: Metric name
            
        Returns:
            MetricAggregate or None if not found
        """
        return self.metrics.get(name)

    def get_metrics_summary(self) -> Dict[str, Any]:
        """Get summary of all metrics.
        
        Returns:
            Dictionary with metrics summary
        """
        summary = {}
        for name, metric in self.metrics.items():
            recent = metric.get_recent(minutes=5)
            if recent:
                summary[name] = {
                    "count": len(recent),
                    "average": metric.get_average(minutes=5),
                    "latest_value": recent[-1].value,
                    "latest_timestamp": recent[-1].timestamp.isoformat(),
                }
        return summary

    def clear_metrics(self, name: Optional[str] = None):
        """Clear metrics.
        
        Args:
            name: Specific metric to clear (None for all)
        """
        if name:
            if name in self.metrics:
                del self.metrics[name]
        else:
            self.metrics.clear()


# Global metrics collector instance
_metrics_collector: Optional[MetricsCollector] = None


def get_metrics_collector() -> MetricsCollector:
    """Get global metrics collector instance.
    
    Returns:
        MetricsCollector instance
    """
    global _metrics_collector
    if _metrics_collector is None:
        _metrics_collector = MetricsCollector()
    return _metrics_collector

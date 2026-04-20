"""Tests for logging, monitoring, and error handling framework."""

import json
import logging
import pytest
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock

from app.core.alerts import (
    Alert,
    AlertManager,
    AlertSeverity,
    AlertThreshold,
    AlertType,
    get_alert_manager,
)
from app.core.error_handler import ErrorHandlerMiddleware, setup_error_handlers
from app.core.exceptions import PhishingDetectionException
from app.core.logging import JSONFormatter, PlainFormatter, setup_logging, get_logger
from app.core.metrics import MetricsCollector, get_metrics_collector
from app.core.monitoring import (
    PerformanceMetrics,
    PerformanceMonitor,
    ResponseTimeMiddleware,
    get_performance_monitor,
)


class TestJSONFormatter:
    """Tests for JSON logging formatter."""

    def test_format_basic_log_record(self):
        """Test formatting basic log record."""
        formatter = JSONFormatter()
        record = logging.LogRecord(
            name="test_logger",
            level=logging.INFO,
            pathname="test.py",
            lineno=10,
            msg="Test message",
            args=(),
            exc_info=None,
        )

        result = formatter.format(record)
        data = json.loads(result)

        assert data["level"] == "INFO"
        assert data["logger"] == "test_logger"
        assert data["message"] == "Test message"
        assert data["line"] == 10
        assert "timestamp" in data

    def test_format_with_extra_fields(self):
        """Test formatting with extra fields."""
        formatter = JSONFormatter()
        record = logging.LogRecord(
            name="test_logger",
            level=logging.INFO,
            pathname="test.py",
            lineno=10,
            msg="Test message",
            args=(),
            exc_info=None,
        )
        record.user_id = "user123"
        record.request_id = "req456"
        record.duration_ms = 45.5

        result = formatter.format(record)
        data = json.loads(result)

        assert data["user_id"] == "user123"
        assert data["request_id"] == "req456"
        assert data["duration_ms"] == 45.5

    def test_format_with_exception(self):
        """Test formatting with exception info."""
        formatter = JSONFormatter()
        try:
            raise ValueError("Test error")
        except ValueError:
            import sys

            exc_info = sys.exc_info()

        record = logging.LogRecord(
            name="test_logger",
            level=logging.ERROR,
            pathname="test.py",
            lineno=10,
            msg="Error occurred",
            args=(),
            exc_info=exc_info,
        )

        result = formatter.format(record)
        data = json.loads(result)

        assert data["level"] == "ERROR"
        assert "exception" in data
        assert "ValueError" in data["exception"]


class TestPlainFormatter:
    """Tests for plain text logging formatter."""

    def test_format_basic_log_record(self):
        """Test formatting basic log record."""
        formatter = PlainFormatter()
        record = logging.LogRecord(
            name="test_logger",
            level=logging.INFO,
            pathname="test.py",
            lineno=10,
            msg="Test message",
            args=(),
            exc_info=None,
        )

        result = formatter.format(record)

        assert "test_logger" in result
        assert "INFO" in result
        assert "Test message" in result


class TestPerformanceMetrics:
    """Tests for performance metrics."""

    def test_create_metrics(self):
        """Test creating performance metrics."""
        metrics = PerformanceMetrics(
            operation_name="test_operation",
            start_time=100.0,
        )

        assert metrics.operation_name == "test_operation"
        assert metrics.start_time == 100.0
        assert metrics.status == "pending"
        assert metrics.duration_ms is None

    def test_complete_metrics_success(self):
        """Test completing metrics with success."""
        metrics = PerformanceMetrics(
            operation_name="test_operation",
            start_time=100.0,
        )
        metrics.complete(status="success")

        assert metrics.status == "success"
        assert metrics.duration_ms is not None
        assert metrics.duration_ms >= 0
        assert metrics.error_message is None

    def test_complete_metrics_error(self):
        """Test completing metrics with error."""
        metrics = PerformanceMetrics(
            operation_name="test_operation",
            start_time=100.0,
        )
        metrics.complete(status="error", error_message="Test error")

        assert metrics.status == "error"
        assert metrics.error_message == "Test error"

    def test_metrics_to_dict(self):
        """Test converting metrics to dictionary."""
        metrics = PerformanceMetrics(
            operation_name="test_operation",
            start_time=100.0,
            metadata={"key": "value"},
        )
        metrics.complete(status="success")

        result = metrics.to_dict()

        assert result["operation_name"] == "test_operation"
        assert result["status"] == "success"
        assert result["metadata"] == {"key": "value"}


class TestPerformanceMonitor:
    """Tests for performance monitoring."""

    @pytest.mark.asyncio
    async def test_track_successful_operation(self):
        """Test tracking successful operation."""
        monitor = PerformanceMonitor()

        async with monitor.track("test_operation") as metrics:
            assert metrics.operation_name == "test_operation"

        assert len(monitor.metrics["test_operation"]) == 1
        assert monitor.metrics["test_operation"][0].status == "success"

    @pytest.mark.asyncio
    async def test_track_failed_operation(self):
        """Test tracking failed operation."""
        monitor = PerformanceMonitor()

        with pytest.raises(ValueError):
            async with monitor.track("test_operation"):
                raise ValueError("Test error")

        assert len(monitor.metrics["test_operation"]) == 1
        assert monitor.metrics["test_operation"][0].status == "error"
        assert "Test error" in monitor.metrics["test_operation"][0].error_message

    def test_get_metrics_summary(self):
        """Test getting metrics summary."""
        monitor = PerformanceMonitor()

        # Add some test metrics
        metrics1 = PerformanceMetrics("test_op", 100.0)
        metrics1.complete(status="success")
        metrics1.duration_ms = 50.0
        monitor._record_metrics(metrics1)

        metrics2 = PerformanceMetrics("test_op", 100.0)
        metrics2.complete(status="success")
        metrics2.duration_ms = 100.0
        monitor._record_metrics(metrics2)

        summary = monitor.get_metrics_summary("test_op")

        assert summary["operation"] == "test_op"
        assert summary["count"] == 2
        assert summary["success_count"] == 2
        assert summary["error_count"] == 0
        assert summary["min_ms"] == 50.0
        assert summary["max_ms"] == 100.0
        assert summary["avg_ms"] == 75.0


class TestMetricsCollector:
    """Tests for metrics collection."""

    def test_record_metric(self):
        """Test recording a metric."""
        collector = MetricsCollector()
        collector.record_metric("test_metric", 42.0)

        assert "test_metric" in collector.metrics
        assert len(collector.metrics["test_metric"].points) == 1
        assert collector.metrics["test_metric"].points[0].value == 42.0

    def test_record_response_time(self):
        """Test recording response time."""
        collector = MetricsCollector()
        collector.record_response_time("/api/test", 45.5)

        assert "api_response_time_ms" in collector.metrics
        metric = collector.metrics["api_response_time_ms"]
        assert metric.points[0].value == 45.5
        assert metric.points[0].labels["endpoint"] == "/api/test"

    def test_record_cache_hit(self):
        """Test recording cache hit."""
        collector = MetricsCollector()
        collector.record_cache_hit("domain_reputation", True)
        collector.record_cache_hit("domain_reputation", False)

        assert "cache_hit_rate" in collector.metrics
        metric = collector.metrics["cache_hit_rate"]
        assert len(metric.points) == 2
        assert metric.points[0].value == 1.0
        assert metric.points[1].value == 0.0

    def test_record_detection_result(self):
        """Test recording detection result."""
        collector = MetricsCollector()
        collector.record_detection_result("nlp_engine", "PHISHING", 0.95)

        assert "detection_confidence" in collector.metrics
        metric = collector.metrics["detection_confidence"]
        assert metric.points[0].value == 0.95
        assert metric.points[0].labels["engine"] == "nlp_engine"
        assert metric.points[0].labels["verdict"] == "PHISHING"

    def test_record_error(self):
        """Test recording error."""
        collector = MetricsCollector()
        collector.record_error("connection_error", "/api/analyze")

        assert "error_count" in collector.metrics
        metric = collector.metrics["error_count"]
        assert metric.points[0].value == 1.0
        assert metric.points[0].labels["error_type"] == "connection_error"

    def test_get_metrics_summary(self):
        """Test getting metrics summary."""
        collector = MetricsCollector()
        collector.record_metric("test_metric", 10.0)
        collector.record_metric("test_metric", 20.0)

        summary = collector.get_metrics_summary()

        assert "test_metric" in summary
        assert summary["test_metric"]["count"] == 2
        assert summary["test_metric"]["average"] == 15.0


class TestAlertManager:
    """Tests for alert management."""

    def test_create_alert(self):
        """Test creating an alert."""
        alert = Alert(
            alert_type=AlertType.HIGH_ERROR_RATE,
            severity=AlertSeverity.ERROR,
            message="Error rate exceeded",
            timestamp=datetime.utcnow(),
            metadata={"error_rate": 0.1},
        )

        assert alert.alert_type == AlertType.HIGH_ERROR_RATE
        assert alert.severity == AlertSeverity.ERROR
        assert alert.message == "Error rate exceeded"
        assert not alert.acknowledged

    def test_alert_to_dict(self):
        """Test converting alert to dictionary."""
        alert = Alert(
            alert_type=AlertType.HIGH_ERROR_RATE,
            severity=AlertSeverity.ERROR,
            message="Error rate exceeded",
            timestamp=datetime.utcnow(),
            metadata={"error_rate": 0.1},
        )

        result = alert.to_dict()

        assert result["alert_type"] == "high_error_rate"
        assert result["severity"] == "error"
        assert result["message"] == "Error rate exceeded"
        assert result["metadata"]["error_rate"] == 0.1

    def test_set_threshold(self):
        """Test setting alert threshold."""
        manager = AlertManager()
        threshold = AlertThreshold(
            alert_type=AlertType.HIGH_ERROR_RATE,
            threshold_value=0.05,
            window_seconds=60,
            severity=AlertSeverity.ERROR,
        )

        manager.set_threshold(AlertType.HIGH_ERROR_RATE, threshold)

        assert AlertType.HIGH_ERROR_RATE in manager.thresholds
        assert manager.thresholds[AlertType.HIGH_ERROR_RATE].threshold_value == 0.05

    def test_trigger_alert(self):
        """Test triggering an alert."""
        manager = AlertManager()
        manager.trigger_alert(
            AlertType.HIGH_ERROR_RATE,
            "Error rate exceeded 5%",
            metadata={"error_rate": 0.1},
        )

        assert len(manager.alerts) == 1
        assert manager.alerts[0].alert_type == AlertType.HIGH_ERROR_RATE
        assert manager.alerts[0].message == "Error rate exceeded 5%"

    def test_acknowledge_alert(self):
        """Test acknowledging an alert."""
        manager = AlertManager()
        manager.trigger_alert(AlertType.HIGH_ERROR_RATE, "Test alert")

        assert not manager.alerts[0].acknowledged

        manager.acknowledge_alert(0)

        assert manager.alerts[0].acknowledged

    def test_get_active_alerts(self):
        """Test getting active alerts."""
        manager = AlertManager()
        manager.trigger_alert(AlertType.HIGH_ERROR_RATE, "Alert 1")
        manager.trigger_alert(AlertType.HIGH_RESPONSE_TIME, "Alert 2")

        manager.acknowledge_alert(0)

        active = manager.get_active_alerts()

        assert len(active) == 1
        assert active[0].alert_type == AlertType.HIGH_RESPONSE_TIME

    def test_get_alerts_by_severity(self):
        """Test getting alerts by severity."""
        manager = AlertManager()
        manager.trigger_alert(AlertType.HIGH_ERROR_RATE, "Error alert")
        manager.trigger_alert(AlertType.DATABASE_CONNECTION_FAILURE, "Critical alert")

        critical = manager.get_alerts_by_severity(AlertSeverity.CRITICAL)
        error = manager.get_alerts_by_severity(AlertSeverity.ERROR)

        assert len(critical) == 1
        assert len(error) == 1

    def test_get_alerts_summary(self):
        """Test getting alerts summary."""
        manager = AlertManager()
        manager.trigger_alert(AlertType.HIGH_ERROR_RATE, "Alert 1")
        manager.trigger_alert(AlertType.DATABASE_CONNECTION_FAILURE, "Alert 2")

        summary = manager.get_alerts_summary()

        assert summary["total_alerts"] == 2
        assert summary["active_alerts"] == 2
        assert summary["critical_alerts"] == 1
        assert summary["error_alerts"] == 1

    def test_register_and_call_handler(self):
        """Test registering and calling alert handler."""
        manager = AlertManager()
        handler_called = []

        def test_handler(alert: Alert):
            handler_called.append(alert)

        manager.register_handler(AlertType.HIGH_ERROR_RATE, test_handler)
        manager.trigger_alert(AlertType.HIGH_ERROR_RATE, "Test alert")

        assert len(handler_called) == 1
        assert handler_called[0].message == "Test alert"

    def test_clear_alerts(self):
        """Test clearing alerts."""
        manager = AlertManager()
        manager.trigger_alert(AlertType.HIGH_ERROR_RATE, "Alert 1")
        manager.trigger_alert(AlertType.HIGH_RESPONSE_TIME, "Alert 2")

        assert len(manager.alerts) == 2

        manager.clear_alerts(AlertType.HIGH_ERROR_RATE)

        assert len(manager.alerts) == 1
        assert manager.alerts[0].alert_type == AlertType.HIGH_RESPONSE_TIME


class TestErrorHandling:
    """Tests for error handling."""

    def test_phishing_detection_exception(self):
        """Test PhishingDetectionException."""
        exc = PhishingDetectionException(
            message="Test error",
            error_code="TEST_ERROR",
            status_code=400,
        )

        assert exc.message == "Test error"
        assert exc.error_code == "TEST_ERROR"
        assert exc.status_code == 400

    @pytest.mark.asyncio
    async def test_error_handler_middleware(self):
        """Test error handler middleware."""
        app = MagicMock()
        middleware = ErrorHandlerMiddleware(app)

        request = MagicMock()
        request.url.path = "/api/test"
        request.method = "GET"

        async def call_next(req):
            return MagicMock(status_code=200)

        response = await middleware.dispatch(request, call_next)

        assert response.status_code == 200


class TestGlobalInstances:
    """Tests for global singleton instances."""

    def test_get_performance_monitor(self):
        """Test getting performance monitor instance."""
        monitor1 = get_performance_monitor()
        monitor2 = get_performance_monitor()

        assert monitor1 is monitor2

    def test_get_metrics_collector(self):
        """Test getting metrics collector instance."""
        collector1 = get_metrics_collector()
        collector2 = get_metrics_collector()

        assert collector1 is collector2

    def test_get_alert_manager(self):
        """Test getting alert manager instance."""
        manager1 = get_alert_manager()
        manager2 = get_alert_manager()

        assert manager1 is manager2

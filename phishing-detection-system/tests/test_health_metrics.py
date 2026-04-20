"""Tests for health check and metrics endpoints."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

from app.services.health_check_service import HealthCheckService, ComponentStatus
from app.core.metrics import MetricsCollector, MetricPoint
from app.core.monitoring import PerformanceMonitor, PerformanceMetrics


class TestComponentStatus:
    """Tests for ComponentStatus class."""

    def test_component_status_creation(self):
        """Test creating a component status."""
        status = ComponentStatus(
            name="database",
            healthy=True,
            message="Connected",
            response_time_ms=10.5,
        )
        
        assert status.name == "database"
        assert status.healthy is True
        assert status.message == "Connected"
        assert status.response_time_ms == 10.5
        assert status.timestamp is not None

    def test_component_status_to_dict(self):
        """Test converting component status to dictionary."""
        status = ComponentStatus(
            name="redis",
            healthy=False,
            message="Connection timeout",
            response_time_ms=5000.0,
        )
        
        status_dict = status.to_dict()
        
        assert status_dict["name"] == "redis"
        assert status_dict["healthy"] is False
        assert status_dict["message"] == "Connection timeout"
        assert status_dict["response_time_ms"] == 5000.0
        assert "timestamp" in status_dict


class TestHealthCheckService:
    """Tests for HealthCheckService."""

    @pytest.mark.asyncio
    async def test_check_database_healthy(self):
        """Test database health check when healthy."""
        service = HealthCheckService()
        
        # Mock MongoDB manager
        mock_db_manager = AsyncMock()
        mock_db_manager.health_check = AsyncMock(return_value=True)
        
        with patch("app.services.health_check_service.get_mongodb", return_value=mock_db_manager):
            status = await service.check_database()
        
        assert status.name == "database"
        assert status.healthy is True
        assert "connected" in status.message.lower()

    @pytest.mark.asyncio
    async def test_check_database_unhealthy(self):
        """Test database health check when unhealthy."""
        service = HealthCheckService()
        
        # Mock MongoDB manager
        mock_db_manager = AsyncMock()
        mock_db_manager.health_check = AsyncMock(return_value=False)
        
        with patch("app.services.health_check_service.get_mongodb", return_value=mock_db_manager):
            status = await service.check_database()
        
        assert status.name == "database"
        assert status.healthy is False

    @pytest.mark.asyncio
    async def test_check_database_not_initialized(self):
        """Test database health check when not initialized."""
        service = HealthCheckService()
        
        with patch("app.services.health_check_service.get_mongodb", return_value=None):
            status = await service.check_database()
        
        assert status.name == "database"
        assert status.healthy is False
        assert "not initialized" in status.message.lower()

    @pytest.mark.asyncio
    async def test_check_database_exception(self):
        """Test database health check with exception."""
        service = HealthCheckService()
        
        # Mock MongoDB manager that raises exception
        mock_db_manager = AsyncMock()
        mock_db_manager.health_check = AsyncMock(side_effect=Exception("Connection error"))
        
        with patch("app.services.health_check_service.get_mongodb", return_value=mock_db_manager):
            status = await service.check_database()
        
        assert status.name == "database"
        assert status.healthy is False
        assert "error" in status.message.lower()

    @pytest.mark.asyncio
    async def test_check_redis_healthy(self):
        """Test Redis health check when healthy."""
        service = HealthCheckService()
        
        # Mock Redis client
        mock_redis = AsyncMock()
        mock_redis.ping = AsyncMock(return_value=True)
        
        with patch("app.services.health_check_service.get_redis", return_value=mock_redis):
            status = await service.check_redis()
        
        assert status.name == "redis"
        assert status.healthy is True
        assert "connected" in status.message.lower()

    @pytest.mark.asyncio
    async def test_check_redis_unhealthy(self):
        """Test Redis health check when unhealthy."""
        service = HealthCheckService()
        
        # Mock Redis client
        mock_redis = AsyncMock()
        mock_redis.ping = AsyncMock(return_value=False)
        
        with patch("app.services.health_check_service.get_redis", return_value=mock_redis):
            status = await service.check_redis()
        
        assert status.name == "redis"
        assert status.healthy is False

    @pytest.mark.asyncio
    async def test_check_redis_not_initialized(self):
        """Test Redis health check when not initialized."""
        service = HealthCheckService()
        
        with patch("app.services.health_check_service.get_redis", return_value=None):
            status = await service.check_redis()
        
        assert status.name == "redis"
        assert status.healthy is False
        assert "not initialized" in status.message.lower()

    @pytest.mark.asyncio
    async def test_check_all_components(self):
        """Test checking all components."""
        service = HealthCheckService()
        
        # Mock both database and Redis
        mock_db_manager = AsyncMock()
        mock_db_manager.health_check = AsyncMock(return_value=True)
        
        mock_redis = AsyncMock()
        mock_redis.ping = AsyncMock(return_value=True)
        
        with patch("app.services.health_check_service.get_mongodb", return_value=mock_db_manager):
            with patch("app.services.health_check_service.get_redis", return_value=mock_redis):
                components = await service.check_all_components()
        
        assert "database" in components
        assert "redis" in components
        assert components["database"].healthy is True
        assert components["redis"].healthy is True

    @pytest.mark.asyncio
    async def test_get_health_status_all_healthy(self):
        """Test getting health status when all components are healthy."""
        service = HealthCheckService()
        
        # Mock both database and Redis
        mock_db_manager = AsyncMock()
        mock_db_manager.health_check = AsyncMock(return_value=True)
        
        mock_redis = AsyncMock()
        mock_redis.ping = AsyncMock(return_value=True)
        
        with patch("app.services.health_check_service.get_mongodb", return_value=mock_db_manager):
            with patch("app.services.health_check_service.get_redis", return_value=mock_redis):
                health_status = await service.get_health_status()
        
        assert health_status["status"] == "healthy"
        assert health_status["service"] == "phishing-detection-api"
        assert health_status["version"] == "0.1.0"
        assert "components" in health_status
        assert health_status["components"]["database"]["healthy"] is True
        assert health_status["components"]["redis"]["healthy"] is True

    @pytest.mark.asyncio
    async def test_get_health_status_unhealthy(self):
        """Test getting health status when a component is unhealthy."""
        service = HealthCheckService()
        
        # Mock database as healthy, Redis as unhealthy
        mock_db_manager = AsyncMock()
        mock_db_manager.health_check = AsyncMock(return_value=True)
        
        mock_redis = AsyncMock()
        mock_redis.ping = AsyncMock(return_value=False)
        
        with patch("app.services.health_check_service.get_mongodb", return_value=mock_db_manager):
            with patch("app.services.health_check_service.get_redis", return_value=mock_redis):
                health_status = await service.get_health_status()
        
        assert health_status["status"] == "unhealthy"
        assert health_status["components"]["database"]["healthy"] is True
        assert health_status["components"]["redis"]["healthy"] is False

    @pytest.mark.asyncio
    async def test_get_readiness_status_ready(self):
        """Test getting readiness status when ready."""
        service = HealthCheckService()
        
        # Mock database as healthy (critical component)
        mock_db_manager = AsyncMock()
        mock_db_manager.health_check = AsyncMock(return_value=True)
        
        mock_redis = AsyncMock()
        mock_redis.ping = AsyncMock(return_value=True)
        
        with patch("app.services.health_check_service.get_mongodb", return_value=mock_db_manager):
            with patch("app.services.health_check_service.get_redis", return_value=mock_redis):
                readiness_status = await service.get_readiness_status()
        
        assert readiness_status["status"] == "ready"
        assert readiness_status["service"] == "phishing-detection-api"

    @pytest.mark.asyncio
    async def test_get_readiness_status_not_ready(self):
        """Test getting readiness status when not ready."""
        service = HealthCheckService()
        
        # Mock database as unhealthy (critical component)
        mock_db_manager = AsyncMock()
        mock_db_manager.health_check = AsyncMock(return_value=False)
        
        mock_redis = AsyncMock()
        mock_redis.ping = AsyncMock(return_value=True)
        
        with patch("app.services.health_check_service.get_mongodb", return_value=mock_db_manager):
            with patch("app.services.health_check_service.get_redis", return_value=mock_redis):
                readiness_status = await service.get_readiness_status()
        
        assert readiness_status["status"] == "not_ready"


class TestMetricsCollector:
    """Tests for MetricsCollector."""

    def test_record_metric(self):
        """Test recording a metric."""
        collector = MetricsCollector()
        
        collector.record_metric("test_metric", 42.0, labels={"type": "test"})
        
        metric = collector.get_metric("test_metric")
        assert metric is not None
        assert metric.name == "test_metric"
        assert len(metric.points) == 1
        assert metric.points[0].value == 42.0

    def test_record_response_time(self):
        """Test recording response time."""
        collector = MetricsCollector()
        
        collector.record_response_time("/api/v1/health", 25.5)
        
        metric = collector.get_metric("api_response_time_ms")
        assert metric is not None
        assert len(metric.points) == 1
        assert metric.points[0].value == 25.5
        assert metric.points[0].labels["endpoint"] == "/api/v1/health"

    def test_record_cache_hit(self):
        """Test recording cache hit."""
        collector = MetricsCollector()
        
        collector.record_cache_hit("domain_reputation", True)
        collector.record_cache_hit("domain_reputation", False)
        
        metric = collector.get_metric("cache_hit_rate")
        assert metric is not None
        assert len(metric.points) == 2

    def test_record_detection_result(self):
        """Test recording detection result."""
        collector = MetricsCollector()
        
        collector.record_detection_result("url_analyzer", "PHISHING", 0.95)
        
        metric = collector.get_metric("detection_confidence")
        assert metric is not None
        assert len(metric.points) == 1
        assert metric.points[0].value == 0.95

    def test_record_error(self):
        """Test recording error."""
        collector = MetricsCollector()
        
        collector.record_error("ValueError", "/api/v1/analyze")
        
        metric = collector.get_metric("error_count")
        assert metric is not None
        assert len(metric.points) == 1

    def test_get_metrics_summary(self):
        """Test getting metrics summary."""
        collector = MetricsCollector()
        
        collector.record_metric("metric1", 10.0)
        collector.record_metric("metric1", 20.0)
        collector.record_metric("metric2", 30.0)
        
        summary = collector.get_metrics_summary()
        
        assert "metric1" in summary
        assert "metric2" in summary
        assert summary["metric1"]["count"] == 2
        assert summary["metric2"]["count"] == 1

    def test_clear_metrics(self):
        """Test clearing metrics."""
        collector = MetricsCollector()
        
        collector.record_metric("metric1", 10.0)
        collector.record_metric("metric2", 20.0)
        
        collector.clear_metrics("metric1")
        
        assert collector.get_metric("metric1") is None
        assert collector.get_metric("metric2") is not None

    def test_clear_all_metrics(self):
        """Test clearing all metrics."""
        collector = MetricsCollector()
        
        collector.record_metric("metric1", 10.0)
        collector.record_metric("metric2", 20.0)
        
        collector.clear_metrics()
        
        assert collector.get_metric("metric1") is None
        assert collector.get_metric("metric2") is None


class TestPerformanceMonitor:
    """Tests for PerformanceMonitor."""

    @pytest.mark.asyncio
    async def test_track_successful_operation(self):
        """Test tracking a successful operation."""
        monitor = PerformanceMonitor()
        
        async with monitor.track("test_operation") as metrics:
            assert metrics.operation_name == "test_operation"
            assert metrics.status == "pending"
        
        assert metrics.status == "success"
        assert metrics.duration_ms is not None
        assert metrics.duration_ms > 0

    @pytest.mark.asyncio
    async def test_track_failed_operation(self):
        """Test tracking a failed operation."""
        monitor = PerformanceMonitor()
        
        with pytest.raises(ValueError):
            async with monitor.track("test_operation") as metrics:
                raise ValueError("Test error")
        
        assert metrics.status == "error"
        assert "Test error" in metrics.error_message

    def test_get_metrics_summary(self):
        """Test getting metrics summary."""
        monitor = PerformanceMonitor()
        
        # Manually add some metrics
        metrics1 = PerformanceMetrics("operation1", 0.0)
        metrics1.complete()
        metrics1.duration_ms = 10.0
        
        metrics2 = PerformanceMetrics("operation1", 0.0)
        metrics2.complete()
        metrics2.duration_ms = 20.0
        
        monitor._record_metrics(metrics1)
        monitor._record_metrics(metrics2)
        
        summary = monitor.get_metrics_summary("operation1")
        
        assert summary["operation"] == "operation1"
        assert summary["count"] == 2
        assert summary["success_count"] == 2
        assert summary["error_count"] == 0
        assert summary["min_ms"] == 10.0
        assert summary["max_ms"] == 20.0

    def test_clear_metrics(self):
        """Test clearing metrics."""
        monitor = PerformanceMonitor()
        
        metrics = PerformanceMetrics("operation1", 0.0)
        metrics.complete()
        monitor._record_metrics(metrics)
        
        monitor.clear_metrics("operation1")
        
        assert "operation1" not in monitor.metrics


class TestMetricsEndpoints:
    """Integration tests for metrics endpoints."""

    @pytest.mark.asyncio
    async def test_get_metrics_endpoint(self):
        """Test GET /api/v1/metrics endpoint."""
        from fastapi.testclient import TestClient
        from app.main import app
        
        client = TestClient(app)
        response = client.get("/api/v1/metrics")
        
        assert response.status_code == 200
        data = response.json()
        assert "timestamp" in data
        assert "metrics" in data
        assert "performance" in data

    @pytest.mark.asyncio
    async def test_get_prometheus_metrics_endpoint(self):
        """Test GET /api/v1/metrics/prometheus endpoint."""
        from fastapi.testclient import TestClient
        from app.main import app
        
        client = TestClient(app)
        response = client.get("/api/v1/metrics/prometheus")
        
        assert response.status_code == 200
        assert "phishing_detection_metrics" in response.text

    @pytest.mark.asyncio
    async def test_get_performance_metrics_endpoint(self):
        """Test GET /api/v1/metrics/performance endpoint."""
        from fastapi.testclient import TestClient
        from app.main import app
        
        client = TestClient(app)
        response = client.get("/api/v1/metrics/performance")
        
        assert response.status_code == 200
        data = response.json()
        assert "timestamp" in data
        assert "performance" in data

    @pytest.mark.asyncio
    async def test_get_cache_metrics_endpoint(self):
        """Test GET /api/v1/metrics/cache endpoint."""
        from fastapi.testclient import TestClient
        from app.main import app
        
        client = TestClient(app)
        response = client.get("/api/v1/metrics/cache")
        
        assert response.status_code == 200
        data = response.json()
        assert "timestamp" in data

    @pytest.mark.asyncio
    async def test_get_error_metrics_endpoint(self):
        """Test GET /api/v1/metrics/errors endpoint."""
        from fastapi.testclient import TestClient
        from app.main import app
        
        client = TestClient(app)
        response = client.get("/api/v1/metrics/errors")
        
        assert response.status_code == 200
        data = response.json()
        assert "timestamp" in data
        assert "error_count" in data

    @pytest.mark.asyncio
    async def test_get_response_time_metrics_endpoint(self):
        """Test GET /api/v1/metrics/response-times endpoint."""
        from fastapi.testclient import TestClient
        from app.main import app
        
        client = TestClient(app)
        response = client.get("/api/v1/metrics/response-times")
        
        assert response.status_code == 200
        data = response.json()
        assert "timestamp" in data


class TestHealthEndpoints:
    """Integration tests for health endpoints."""

    @pytest.mark.asyncio
    async def test_health_check_endpoint(self):
        """Test GET /api/v1/health endpoint."""
        from fastapi.testclient import TestClient
        from app.main import app
        
        client = TestClient(app)
        response = client.get("/api/v1/health")
        
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "service" in data
        assert "version" in data
        assert "components" in data

    @pytest.mark.asyncio
    async def test_readiness_check_endpoint(self):
        """Test GET /api/v1/health/ready endpoint."""
        from fastapi.testclient import TestClient
        from app.main import app
        
        client = TestClient(app)
        response = client.get("/api/v1/health/ready")
        
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "service" in data
        assert "components" in data

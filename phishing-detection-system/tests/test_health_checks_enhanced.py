"""Tests for enhanced health check service."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

from app.services.health_check_service import HealthCheckService, ComponentStatus


@pytest.fixture
def health_service():
    """Create health check service instance."""
    return HealthCheckService()


@pytest.fixture
def mock_mongodb():
    """Mock MongoDB manager."""
    mock_db = AsyncMock()
    mock_db.health_check = AsyncMock(return_value=True)
    mock_db.db = MagicMock()
    mock_db.db.command = AsyncMock(return_value={
        "connections": {"current": 5},
        "uptime": 86400,
        "version": "6.0.0"
    })
    return mock_db


@pytest.fixture
def mock_redis():
    """Mock Redis client."""
    mock_redis = AsyncMock()
    mock_redis.ping = AsyncMock(return_value=True)
    mock_redis.info = AsyncMock(return_value={
        "connected_clients": 10,
        "used_memory_human": "256M",
        "uptime_in_seconds": 86400,
        "redis_version": "7.0.0"
    })
    return mock_redis


class TestComponentStatus:
    """Test ComponentStatus class."""

    def test_component_status_creation(self):
        """Test creating component status."""
        status = ComponentStatus(
            name="test",
            healthy=True,
            message="Test message",
            response_time_ms=10.5,
            details={"key": "value"}
        )
        
        assert status.name == "test"
        assert status.healthy is True
        assert status.message == "Test message"
        assert status.response_time_ms == 10.5
        assert status.details == {"key": "value"}
        assert isinstance(status.timestamp, datetime)

    def test_component_status_to_dict(self):
        """Test converting component status to dictionary."""
        status = ComponentStatus(
            name="test",
            healthy=True,
            message="Test message",
            response_time_ms=10.5,
            details={"key": "value"}
        )
        
        result = status.to_dict()
        
        assert result["name"] == "test"
        assert result["healthy"] is True
        assert result["message"] == "Test message"
        assert result["response_time_ms"] == 10.5
        assert result["details"] == {"key": "value"}
        assert "timestamp" in result

    def test_component_status_without_details(self):
        """Test component status without details."""
        status = ComponentStatus(
            name="test",
            healthy=True,
            message="Test message"
        )
        
        result = status.to_dict()
        # Details should be included even if empty
        assert "details" in result
        assert result["details"] == {}


class TestDatabaseHealthCheck:
    """Test database health check."""

    @pytest.mark.asyncio
    async def test_database_healthy(self, health_service, mock_mongodb):
        """Test database health check when healthy."""
        with patch('app.services.health_check_service.get_mongodb', return_value=mock_mongodb):
            status = await health_service.check_database()
            
            assert status.name == "database"
            assert status.healthy is True
            assert "MongoDB connected" in status.message
            assert status.response_time_ms > 0
            assert "connections" in status.details
            assert "version" in status.details

    @pytest.mark.asyncio
    async def test_database_unhealthy(self, health_service):
        """Test database health check when unhealthy."""
        mock_db = AsyncMock()
        mock_db.health_check = AsyncMock(return_value=False)
        
        with patch('app.services.health_check_service.get_mongodb', return_value=mock_db):
            status = await health_service.check_database()
            
            assert status.name == "database"
            assert status.healthy is False
            assert "failed" in status.message.lower()

    @pytest.mark.asyncio
    async def test_database_not_initialized(self, health_service):
        """Test database health check when not initialized."""
        with patch('app.services.health_check_service.get_mongodb', return_value=None):
            status = await health_service.check_database()
            
            assert status.name == "database"
            assert status.healthy is False
            assert "not initialized" in status.message

    @pytest.mark.asyncio
    async def test_database_exception(self, health_service):
        """Test database health check with exception."""
        mock_db = AsyncMock()
        mock_db.health_check = AsyncMock(side_effect=Exception("Connection error"))
        
        with patch('app.services.health_check_service.get_mongodb', return_value=mock_db):
            status = await health_service.check_database()
            
            assert status.name == "database"
            assert status.healthy is False
            assert "error" in status.message.lower()


class TestRedisHealthCheck:
    """Test Redis health check."""

    @pytest.mark.asyncio
    async def test_redis_healthy(self, health_service, mock_redis):
        """Test Redis health check when healthy."""
        with patch('app.services.health_check_service.get_redis', return_value=mock_redis):
            status = await health_service.check_redis()
            
            assert status.name == "redis"
            assert status.healthy is True
            assert "Redis connected" in status.message
            assert status.response_time_ms > 0
            assert "connected_clients" in status.details
            assert "version" in status.details

    @pytest.mark.asyncio
    async def test_redis_unhealthy(self, health_service):
        """Test Redis health check when unhealthy."""
        mock_redis = AsyncMock()
        mock_redis.ping = AsyncMock(return_value=False)
        
        with patch('app.services.health_check_service.get_redis', return_value=mock_redis):
            status = await health_service.check_redis()
            
            assert status.name == "redis"
            assert status.healthy is False
            assert "failed" in status.message.lower()

    @pytest.mark.asyncio
    async def test_redis_not_initialized(self, health_service):
        """Test Redis health check when not initialized."""
        with patch('app.services.health_check_service.get_redis', return_value=None):
            status = await health_service.check_redis()
            
            assert status.name == "redis"
            assert status.healthy is False
            assert "not initialized" in status.message

    @pytest.mark.asyncio
    async def test_redis_exception(self, health_service):
        """Test Redis health check with exception."""
        mock_redis = AsyncMock()
        mock_redis.ping = AsyncMock(side_effect=Exception("Connection error"))
        
        with patch('app.services.health_check_service.get_redis', return_value=mock_redis):
            status = await health_service.check_redis()
            
            assert status.name == "redis"
            assert status.healthy is False
            assert "error" in status.message.lower()


class TestExternalAPIsHealthCheck:
    """Test external APIs health check."""

    @pytest.mark.asyncio
    async def test_all_apis_configured(self, health_service):
        """Test external APIs when all are configured."""
        with patch.dict('os.environ', {
            'GEMINI_API_KEY': 'test-key',
            'MISP_API_KEY': 'test-key',
            'OTX_API_KEY': 'test-key'
        }):
            status = await health_service.check_external_apis()
            
            assert status.name == "external_apis"
            assert status.healthy is True
            assert status.details["gemini_configured"] is True
            assert status.details["misp_configured"] is True
            assert status.details["otx_configured"] is True

    @pytest.mark.asyncio
    async def test_some_apis_configured(self, health_service):
        """Test external APIs when some are configured."""
        with patch.dict('os.environ', {
            'GEMINI_API_KEY': 'test-key'
        }, clear=True):
            status = await health_service.check_external_apis()
            
            assert status.name == "external_apis"
            assert status.healthy is True
            assert status.details["gemini_configured"] is True
            assert status.details["misp_configured"] is False
            assert status.details["otx_configured"] is False

    @pytest.mark.asyncio
    async def test_no_apis_configured(self, health_service):
        """Test external APIs when none are configured."""
        with patch.dict('os.environ', {}, clear=True):
            status = await health_service.check_external_apis()
            
            assert status.name == "external_apis"
            assert status.healthy is False
            assert "No external APIs" in status.message


class TestSystemResourcesHealthCheck:
    """Test system resources health check."""

    @pytest.mark.asyncio
    async def test_resources_normal(self, health_service):
        """Test system resources when normal."""
        with patch('psutil.cpu_percent', return_value=50.0), \
             patch('psutil.virtual_memory') as mock_mem, \
             patch('psutil.disk_usage') as mock_disk:
            
            mock_mem.return_value = MagicMock(
                percent=60.0,
                available=1024 * 1024 * 1024
            )
            mock_disk.return_value = MagicMock(
                percent=40.0,
                free=50 * 1024 * 1024 * 1024
            )
            
            status = await health_service.check_system_resources()
            
            assert status.name == "system_resources"
            assert status.healthy is True
            assert "normal" in status.message.lower()
            assert status.details["cpu_percent"] == 50.0
            assert status.details["memory_percent"] == 60.0
            assert status.details["disk_percent"] == 40.0

    @pytest.mark.asyncio
    async def test_resources_high_cpu(self, health_service):
        """Test system resources with high CPU."""
        with patch('psutil.cpu_percent', return_value=95.0), \
             patch('psutil.virtual_memory') as mock_mem, \
             patch('psutil.disk_usage') as mock_disk:
            
            mock_mem.return_value = MagicMock(
                percent=60.0,
                available=1024 * 1024 * 1024
            )
            mock_disk.return_value = MagicMock(
                percent=40.0,
                free=50 * 1024 * 1024 * 1024
            )
            
            status = await health_service.check_system_resources()
            
            assert status.name == "system_resources"
            assert status.healthy is False
            assert "CPU" in status.message

    @pytest.mark.asyncio
    async def test_resources_high_memory(self, health_service):
        """Test system resources with high memory."""
        with patch('psutil.cpu_percent', return_value=50.0), \
             patch('psutil.virtual_memory') as mock_mem, \
             patch('psutil.disk_usage') as mock_disk:
            
            mock_mem.return_value = MagicMock(
                percent=95.0,
                available=1024 * 1024 * 1024
            )
            mock_disk.return_value = MagicMock(
                percent=40.0,
                free=50 * 1024 * 1024 * 1024
            )
            
            status = await health_service.check_system_resources()
            
            assert status.name == "system_resources"
            assert status.healthy is False
            assert "Memory" in status.message


class TestHealthStatus:
    """Test overall health status."""

    @pytest.mark.asyncio
    async def test_all_components_healthy(self, health_service, mock_mongodb, mock_redis):
        """Test health status when all components are healthy."""
        with patch('app.services.health_check_service.get_mongodb', return_value=mock_mongodb), \
             patch('app.services.health_check_service.get_redis', return_value=mock_redis), \
             patch.dict('os.environ', {'GEMINI_API_KEY': 'test'}), \
             patch('psutil.cpu_percent', return_value=50.0), \
             patch('psutil.virtual_memory') as mock_mem, \
             patch('psutil.disk_usage') as mock_disk:
            
            mock_mem.return_value = MagicMock(percent=60.0, available=1024 * 1024 * 1024)
            mock_disk.return_value = MagicMock(percent=40.0, free=50 * 1024 * 1024 * 1024)
            
            result = await health_service.get_health_status()
            
            assert result["status"] == "healthy"
            assert result["service"] == "phishing-detection-api"
            assert "uptime_seconds" in result
            assert result["all_components_healthy"] is True
            assert len(result["components"]) == 4

    @pytest.mark.asyncio
    async def test_critical_component_unhealthy(self, health_service, mock_redis):
        """Test health status when critical component is unhealthy."""
        mock_db = AsyncMock()
        mock_db.health_check = AsyncMock(return_value=False)
        
        with patch('app.services.health_check_service.get_mongodb', return_value=mock_db), \
             patch('app.services.health_check_service.get_redis', return_value=mock_redis), \
             patch.dict('os.environ', {'GEMINI_API_KEY': 'test'}), \
             patch('psutil.cpu_percent', return_value=50.0), \
             patch('psutil.virtual_memory') as mock_mem, \
             patch('psutil.disk_usage') as mock_disk:
            
            mock_mem.return_value = MagicMock(percent=60.0, available=1024 * 1024 * 1024)
            mock_disk.return_value = MagicMock(percent=40.0, free=50 * 1024 * 1024 * 1024)
            
            result = await health_service.get_health_status()
            
            assert result["status"] == "unhealthy"
            assert result["all_components_healthy"] is False


class TestReadinessStatus:
    """Test readiness status."""

    @pytest.mark.asyncio
    async def test_ready(self, health_service, mock_mongodb, mock_redis):
        """Test readiness when service is ready."""
        with patch('app.services.health_check_service.get_mongodb', return_value=mock_mongodb), \
             patch('app.services.health_check_service.get_redis', return_value=mock_redis), \
             patch.dict('os.environ', {'GEMINI_API_KEY': 'test'}), \
             patch('psutil.cpu_percent', return_value=50.0), \
             patch('psutil.virtual_memory') as mock_mem, \
             patch('psutil.disk_usage') as mock_disk:
            
            mock_mem.return_value = MagicMock(percent=60.0, available=1024 * 1024 * 1024)
            mock_disk.return_value = MagicMock(percent=40.0, free=50 * 1024 * 1024 * 1024)
            
            result = await health_service.get_readiness_status()
            
            assert result["status"] == "ready"
            assert result["response_times_acceptable"] is True

    @pytest.mark.asyncio
    async def test_not_ready(self, health_service, mock_redis):
        """Test readiness when service is not ready."""
        mock_db = AsyncMock()
        mock_db.health_check = AsyncMock(return_value=False)
        
        with patch('app.services.health_check_service.get_mongodb', return_value=mock_db), \
             patch('app.services.health_check_service.get_redis', return_value=mock_redis), \
             patch.dict('os.environ', {'GEMINI_API_KEY': 'test'}), \
             patch('psutil.cpu_percent', return_value=50.0), \
             patch('psutil.virtual_memory') as mock_mem, \
             patch('psutil.disk_usage') as mock_disk:
            
            mock_mem.return_value = MagicMock(percent=60.0, available=1024 * 1024 * 1024)
            mock_disk.return_value = MagicMock(percent=40.0, free=50 * 1024 * 1024 * 1024)
            
            result = await health_service.get_readiness_status()
            
            assert result["status"] == "not_ready"


class TestStartupStatus:
    """Test startup status."""

    @pytest.mark.asyncio
    async def test_started(self, health_service, mock_mongodb, mock_redis):
        """Test startup status when service has started."""
        with patch('app.services.health_check_service.get_mongodb', return_value=mock_mongodb), \
             patch('app.services.health_check_service.get_redis', return_value=mock_redis), \
             patch.dict('os.environ', {'GEMINI_API_KEY': 'test'}), \
             patch('psutil.cpu_percent', return_value=50.0), \
             patch('psutil.virtual_memory') as mock_mem, \
             patch('psutil.disk_usage') as mock_disk:
            
            mock_mem.return_value = MagicMock(percent=60.0, available=1024 * 1024 * 1024)
            mock_disk.return_value = MagicMock(percent=40.0, free=50 * 1024 * 1024 * 1024)
            
            result = await health_service.get_startup_status()
            
            assert result["status"] == "started"
            assert "startup_duration_seconds" in result


class TestDeepHealthCheck:
    """Test deep health check."""

    @pytest.mark.asyncio
    async def test_deep_health_check(self, health_service, mock_mongodb, mock_redis):
        """Test deep health check with all details."""
        with patch('app.services.health_check_service.get_mongodb', return_value=mock_mongodb), \
             patch('app.services.health_check_service.get_redis', return_value=mock_redis), \
             patch.dict('os.environ', {'GEMINI_API_KEY': 'test'}), \
             patch('psutil.cpu_percent', return_value=50.0), \
             patch('psutil.virtual_memory') as mock_mem, \
             patch('psutil.disk_usage') as mock_disk:
            
            mock_mem.return_value = MagicMock(percent=60.0, available=1024 * 1024 * 1024)
            mock_disk.return_value = MagicMock(percent=40.0, free=50 * 1024 * 1024 * 1024)
            
            result = await health_service.get_deep_health_check()
            
            assert result["status"] == "healthy"
            assert result["health_score"] == 100
            assert "average_response_time_ms" in result
            assert "summary" in result
            assert result["summary"]["total_components"] == 4
            assert result["summary"]["healthy_components"] == 4
            assert result["summary"]["unhealthy_components"] == 0

    @pytest.mark.asyncio
    async def test_deep_health_check_degraded(self, health_service, mock_mongodb, mock_redis):
        """Test deep health check when degraded."""
        with patch('app.services.health_check_service.get_mongodb', return_value=mock_mongodb), \
             patch('app.services.health_check_service.get_redis', return_value=mock_redis), \
             patch.dict('os.environ', {}, clear=True), \
             patch('psutil.cpu_percent', return_value=95.0), \
             patch('psutil.virtual_memory') as mock_mem, \
             patch('psutil.disk_usage') as mock_disk:
            
            mock_mem.return_value = MagicMock(percent=60.0, available=1024 * 1024 * 1024)
            mock_disk.return_value = MagicMock(percent=40.0, free=50 * 1024 * 1024 * 1024)
            
            result = await health_service.get_deep_health_check()
            
            assert result["status"] == "degraded"
            assert result["health_score"] < 100
            assert result["summary"]["unhealthy_components"] > 0

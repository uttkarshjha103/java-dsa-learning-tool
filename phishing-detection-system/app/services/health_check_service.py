"""Health check service for monitoring system components."""

import logging
import time
import os
import psutil
from datetime import datetime
from typing import Dict, Any, Optional

from app.core.config import get_mongodb, get_redis
from app.core.redis_manager import RedisConnectionManager

logger = logging.getLogger(__name__)


class ComponentStatus:
    """Status of a system component."""

    def __init__(self, name: str, healthy: bool, message: str = "", response_time_ms: float = 0.0, details: Optional[Dict[str, Any]] = None):
        """Initialize component status.
        
        Args:
            name: Component name
            healthy: Whether component is healthy
            message: Status message
            response_time_ms: Response time in milliseconds
            details: Additional component details
        """
        self.name = name
        self.healthy = healthy
        self.message = message
        self.response_time_ms = response_time_ms
        self.details = details or {}
        self.timestamp = datetime.utcnow()

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary.
        
        Returns:
            Dictionary representation
        """
        result = {
            "name": self.name,
            "healthy": self.healthy,
            "message": self.message,
            "response_time_ms": self.response_time_ms,
            "timestamp": self.timestamp.isoformat(),
            "details": self.details,
        }
        return result


class HealthCheckService:
    """Service for checking system health and readiness."""

    def __init__(self):
        """Initialize health check service."""
        self.startup_time = datetime.utcnow()

    async def check_database(self) -> ComponentStatus:
        """Check MongoDB database connectivity with deep health check.
        
        Returns:
            ComponentStatus for database
        """
        start_time = time.time()
        try:
            db_manager = get_mongodb()
            if db_manager is None:
                return ComponentStatus(
                    name="database",
                    healthy=False,
                    message="MongoDB manager not initialized",
                    response_time_ms=0,
                )

            is_healthy = await db_manager.health_check()
            response_time = (time.time() - start_time) * 1000
            
            if is_healthy:
                # Get additional database stats
                details = {}
                try:
                    db = db_manager.db
                    stats = await db.command("serverStatus")
                    details = {
                        "connections": stats.get("connections", {}).get("current", 0),
                        "uptime_seconds": stats.get("uptime", 0),
                        "version": stats.get("version", "unknown"),
                    }
                except Exception as e:
                    logger.warning(f"Could not fetch database stats: {e}")
                
                return ComponentStatus(
                    name="database",
                    healthy=True,
                    message="MongoDB connected and responding",
                    response_time_ms=response_time,
                    details=details,
                )
            else:
                return ComponentStatus(
                    name="database",
                    healthy=False,
                    message="MongoDB health check failed",
                    response_time_ms=response_time,
                )
        except Exception as e:
            response_time = (time.time() - start_time) * 1000
            logger.error(f"Database health check failed: {e}")
            return ComponentStatus(
                name="database",
                healthy=False,
                message=f"Database error: {str(e)}",
                response_time_ms=response_time,
            )

    async def check_redis(self) -> ComponentStatus:
        """Check Redis cache connectivity with deep health check.
        
        Returns:
            ComponentStatus for Redis
        """
        start_time = time.time()
        try:
            redis_client = get_redis()
            if redis_client is None:
                return ComponentStatus(
                    name="redis",
                    healthy=False,
                    message="Redis client not initialized",
                    response_time_ms=0,
                )

            # Test Redis connection with PING
            pong = await redis_client.ping()
            response_time = (time.time() - start_time) * 1000
            
            if pong:
                # Get Redis info
                details = {}
                try:
                    info = await redis_client.info()
                    details = {
                        "connected_clients": info.get("connected_clients", 0),
                        "used_memory_human": info.get("used_memory_human", "unknown"),
                        "uptime_in_seconds": info.get("uptime_in_seconds", 0),
                        "version": info.get("redis_version", "unknown"),
                    }
                except Exception as e:
                    logger.warning(f"Could not fetch Redis info: {e}")
                
                return ComponentStatus(
                    name="redis",
                    healthy=True,
                    message="Redis connected and responding",
                    response_time_ms=response_time,
                    details=details,
                )
            else:
                return ComponentStatus(
                    name="redis",
                    healthy=False,
                    message="Redis PING failed",
                    response_time_ms=response_time,
                )
        except Exception as e:
            response_time = (time.time() - start_time) * 1000
            logger.error(f"Redis health check failed: {e}")
            return ComponentStatus(
                name="redis",
                healthy=False,
                message=f"Redis error: {str(e)}",
                response_time_ms=response_time,
            )

    async def check_external_apis(self) -> ComponentStatus:
        """Check external API connectivity (Gemini, MISP, OTX).
        
        Returns:
            ComponentStatus for external APIs
        """
        start_time = time.time()
        try:
            # Check if API keys are configured
            gemini_key = os.getenv("GEMINI_API_KEY")
            misp_key = os.getenv("MISP_API_KEY")
            otx_key = os.getenv("OTX_API_KEY")
            
            details = {
                "gemini_configured": bool(gemini_key),
                "misp_configured": bool(misp_key),
                "otx_configured": bool(otx_key),
            }
            
            response_time = (time.time() - start_time) * 1000
            
            # Consider healthy if at least one API is configured
            is_healthy = any([gemini_key, misp_key, otx_key])
            
            return ComponentStatus(
                name="external_apis",
                healthy=is_healthy,
                message="External APIs configured" if is_healthy else "No external APIs configured",
                response_time_ms=response_time,
                details=details,
            )
        except Exception as e:
            response_time = (time.time() - start_time) * 1000
            logger.error(f"External API check failed: {e}")
            return ComponentStatus(
                name="external_apis",
                healthy=False,
                message=f"External API check error: {str(e)}",
                response_time_ms=response_time,
            )

    async def check_system_resources(self) -> ComponentStatus:
        """Check system resource usage (CPU, memory, disk).
        
        Returns:
            ComponentStatus for system resources
        """
        start_time = time.time()
        try:
            # Get CPU usage
            cpu_percent = psutil.cpu_percent(interval=0.1)
            
            # Get memory usage
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            
            # Get disk usage
            disk = psutil.disk_usage('/')
            disk_percent = disk.percent
            
            details = {
                "cpu_percent": cpu_percent,
                "memory_percent": memory_percent,
                "memory_available_mb": memory.available / (1024 * 1024),
                "disk_percent": disk_percent,
                "disk_free_gb": disk.free / (1024 * 1024 * 1024),
            }
            
            response_time = (time.time() - start_time) * 1000
            
            # Consider unhealthy if any resource exceeds 90%
            is_healthy = cpu_percent < 90 and memory_percent < 90 and disk_percent < 90
            
            message = "System resources normal"
            if not is_healthy:
                warnings = []
                if cpu_percent >= 90:
                    warnings.append(f"CPU: {cpu_percent}%")
                if memory_percent >= 90:
                    warnings.append(f"Memory: {memory_percent}%")
                if disk_percent >= 90:
                    warnings.append(f"Disk: {disk_percent}%")
                message = f"High resource usage: {', '.join(warnings)}"
            
            return ComponentStatus(
                name="system_resources",
                healthy=is_healthy,
                message=message,
                response_time_ms=response_time,
                details=details,
            )
        except Exception as e:
            response_time = (time.time() - start_time) * 1000
            logger.error(f"System resource check failed: {e}")
            return ComponentStatus(
                name="system_resources",
                healthy=False,
                message=f"Resource check error: {str(e)}",
                response_time_ms=response_time,
            )

    async def check_all_components(self) -> Dict[str, ComponentStatus]:
        """Check all system components.
        
        Returns:
            Dictionary of component statuses
        """
        components = {}
        
        # Check database
        components["database"] = await self.check_database()
        
        # Check Redis
        components["redis"] = await self.check_redis()
        
        # Check external APIs
        components["external_apis"] = await self.check_external_apis()
        
        # Check system resources
        components["system_resources"] = await self.check_system_resources()
        
        return components

    async def get_health_status(self) -> Dict[str, Any]:
        """Get overall health status (liveness probe).
        
        This endpoint checks if the service is running and responsive.
        Used by Kubernetes liveness probe.
        
        Returns:
            Dictionary with health status
        """
        components = await self.check_all_components()
        
        # For liveness, we only care if critical components are responding
        # Service is alive if database and redis are at least responding (even if slow)
        critical_components = ["database", "redis"]
        all_healthy = all(status.healthy for status in components.values())
        critical_healthy = all(
            components[name].healthy
            for name in critical_components
            if name in components
        )
        
        # Calculate uptime
        uptime_seconds = (datetime.utcnow() - self.startup_time).total_seconds()
        
        return {
            "status": "healthy" if critical_healthy else "unhealthy",
            "service": "phishing-detection-api",
            "version": "0.1.0",
            "timestamp": datetime.utcnow().isoformat(),
            "uptime_seconds": uptime_seconds,
            "all_components_healthy": all_healthy,
            "components": {name: status.to_dict() for name, status in components.items()},
        }

    async def get_readiness_status(self) -> Dict[str, Any]:
        """Get readiness status (readiness probe).
        
        This endpoint checks if the service is ready to accept traffic.
        Used by Kubernetes readiness probe.
        
        Returns:
            Dictionary with readiness status
        """
        components = await self.check_all_components()
        
        # Service is ready if critical components are healthy
        critical_components = ["database"]
        is_ready = all(
            components[name].healthy
            for name in critical_components
            if name in components
        )
        
        # Check if response times are acceptable (<100ms for critical components)
        response_times_ok = all(
            components[name].response_time_ms < 100
            for name in critical_components
            if name in components
        )
        
        is_ready = is_ready and response_times_ok
        
        return {
            "status": "ready" if is_ready else "not_ready",
            "service": "phishing-detection-api",
            "timestamp": datetime.utcnow().isoformat(),
            "response_times_acceptable": response_times_ok,
            "components": {name: status.to_dict() for name, status in components.items()},
        }

    async def get_startup_status(self) -> Dict[str, Any]:
        """Get startup status (startup probe).
        
        This endpoint checks if the service has finished initialization.
        Used by Kubernetes startup probe.
        
        Returns:
            Dictionary with startup status
        """
        components = await self.check_all_components()
        
        # Service is started if all critical components are initialized
        critical_components = ["database", "redis"]
        is_started = all(
            components[name].healthy
            for name in critical_components
            if name in components
        )
        
        # Calculate startup time
        startup_duration = (datetime.utcnow() - self.startup_time).total_seconds()
        
        return {
            "status": "started" if is_started else "starting",
            "service": "phishing-detection-api",
            "timestamp": datetime.utcnow().isoformat(),
            "startup_duration_seconds": startup_duration,
            "components": {name: status.to_dict() for name, status in components.items()},
        }

    async def get_deep_health_check(self) -> Dict[str, Any]:
        """Get comprehensive health check with all details.
        
        This endpoint provides detailed health information for monitoring dashboards.
        Not used by Kubernetes probes due to higher overhead.
        
        Returns:
            Dictionary with comprehensive health status
        """
        components = await self.check_all_components()
        
        # Calculate overall health score (0-100)
        total_components = len(components)
        healthy_components = sum(1 for status in components.values() if status.healthy)
        health_score = (healthy_components / total_components * 100) if total_components > 0 else 0
        
        # Calculate average response time
        avg_response_time = sum(
            status.response_time_ms for status in components.values()
        ) / total_components if total_components > 0 else 0
        
        # Determine overall status
        all_healthy = all(status.healthy for status in components.values())
        critical_healthy = all(
            components[name].healthy
            for name in ["database", "redis"]
            if name in components
        )
        
        if all_healthy:
            overall_status = "healthy"
        elif critical_healthy:
            overall_status = "degraded"
        else:
            overall_status = "unhealthy"
        
        return {
            "status": overall_status,
            "health_score": health_score,
            "service": "phishing-detection-api",
            "version": "0.1.0",
            "timestamp": datetime.utcnow().isoformat(),
            "uptime_seconds": (datetime.utcnow() - self.startup_time).total_seconds(),
            "average_response_time_ms": avg_response_time,
            "components": {name: status.to_dict() for name, status in components.items()},
            "summary": {
                "total_components": total_components,
                "healthy_components": healthy_components,
                "unhealthy_components": total_components - healthy_components,
            },
        }

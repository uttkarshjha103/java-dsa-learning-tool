"""Main FastAPI application."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware

from app.api.v1.api import api_router
from app.core.alerts import setup_default_alert_handlers
from app.core.config import (
    close_redis_connection,
    connect_to_redis,
    get_mongodb,
    get_redis,
    set_mongodb_manager,
)
from app.core.database import MongoDBConnectionManager
from app.core.error_handler import ErrorHandlerMiddleware, setup_error_handlers
from app.core.logging import setup_logging
from app.core.middleware import (
    DuplicateRequestMiddleware,
    InputSanitizationMiddleware,
    RateLimitMiddleware,
    RequestValidationMiddleware,
)
from app.core.tracing import setup_tracing, get_tracing_config
from app.core.csrf_protection import CSRFMiddleware
from app.core.ddos_protection import DDoSProtectionMiddleware
from app.core.monitoring import ResponseTimeMiddleware
from app.core.prometheus_metrics import PrometheusMiddleware, get_metrics, get_metrics_content_type
from app.services.threat_feed_scheduler import (
    ThreatFeedScheduler,
    get_threat_feed_scheduler,
    set_threat_feed_scheduler,
)
from app.services.threat_intelligence_service import get_threat_intelligence_service
from config import get_settings

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)

settings = get_settings()

# Setup distributed tracing
tracing_enabled = getattr(settings, "TRACING_ENABLED", True)
if tracing_enabled:
    try:
        tracing_config = setup_tracing(
            service_name=getattr(settings, "SERVICE_NAME", "phishing-detection-api"),
            service_version="0.1.0",
            jaeger_host=getattr(settings, "JAEGER_HOST", "localhost"),
            jaeger_port=getattr(settings, "JAEGER_PORT", 6831),
            otlp_endpoint=getattr(settings, "OTLP_ENDPOINT", None),
            sampling_rate=getattr(settings, "TRACING_SAMPLING_RATE", 0.1),
            enable_console_export=getattr(settings, "TRACING_CONSOLE_EXPORT", False),
        )
        logger.info("Distributed tracing initialized")
    except Exception as e:
        logger.warning(f"Failed to initialize tracing: {e}")
        tracing_config = None
else:
    tracing_config = None
    logger.info("Distributed tracing disabled")

# Setup alert handlers
setup_default_alert_handlers()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan context manager."""
    # Startup
    logger.info("Starting application...")
    
    # Connect to MongoDB
    try:
        db_manager = MongoDBConnectionManager(
            url=settings.MONGODB_URL,
            db_name=settings.MONGODB_DB_NAME,
        )
        db = await db_manager.connect()
        set_mongodb_manager(db_manager)
        logger.info("Connected to MongoDB")
    except Exception as e:
        logger.error(f"Failed to connect to MongoDB: {e}")
        raise

    # Connect to Redis
    try:
        await connect_to_redis(settings.REDIS_URL)
        logger.info("Connected to Redis")
    except Exception as e:
        logger.error(f"Failed to connect to Redis: {e}")

    # Initialize and start threat feed scheduler
    scheduler = None
    if settings.THREAT_FEED_SCHEDULER_ENABLED:
        try:
            threat_intel_service = await get_threat_intelligence_service()
            scheduler = ThreatFeedScheduler(
                threat_intelligence_service=threat_intel_service,
                misp_sync_interval_hours=settings.MISP_SYNC_INTERVAL_HOURS,
                otx_sync_interval_hours=settings.OTX_SYNC_INTERVAL_HOURS,
                enable_on_startup=settings.THREAT_FEED_INITIAL_SYNC_ON_STARTUP,
            )
            await scheduler.start()
            set_threat_feed_scheduler(scheduler)
            logger.info("Threat feed scheduler started")
        except Exception as e:
            logger.error(f"Failed to start threat feed scheduler: {e}")
            # Don't raise - scheduler is optional

    yield

    # Shutdown
    logger.info("Shutting down application...")
    
    # Shutdown tracing
    if tracing_config:
        try:
            tracing_config.shutdown()
            logger.info("Tracing shutdown complete")
        except Exception as e:
            logger.error(f"Error shutting down tracing: {e}")
    
    # Stop threat feed scheduler
    if scheduler:
        try:
            await scheduler.stop()
            logger.info("Threat feed scheduler stopped")
        except Exception as e:
            logger.error(f"Error stopping threat feed scheduler: {e}")
    
    db_manager = get_mongodb()
    if db_manager:
        await db_manager.disconnect()
    await close_redis_connection()
    logger.info("Application shutdown complete")


# Create FastAPI app
app = FastAPI(
    title="Phishing Detection System API",
    description="Real-Time AI/ML-Based Phishing Detection and Prevention System",
    version="0.1.0",
    lifespan=lifespan,
)

# Instrument FastAPI with tracing
if tracing_config:
    try:
        tracing_config.instrument_app(app)
        logger.info("FastAPI instrumented with tracing")
    except Exception as e:
        logger.warning(f"Failed to instrument FastAPI: {e}")

# Setup error handlers
setup_error_handlers(app)

# Add middleware (order matters - innermost first)
# Prometheus metrics collection should be first
app.add_middleware(PrometheusMiddleware)

# Response time tracking
app.add_middleware(ResponseTimeMiddleware)

# Error handling
app.add_middleware(ErrorHandlerMiddleware)

# DDoS protection and WAF (should be early to block malicious requests)
app.add_middleware(DDoSProtectionMiddleware, redis_client=None)

# CSRF protection
app.add_middleware(CSRFMiddleware, secret_key=settings.SECRET_KEY)

# Input sanitization should be early to clean data
app.add_middleware(InputSanitizationMiddleware)

# Request validation
app.add_middleware(RequestValidationMiddleware)

# Duplicate request detection
app.add_middleware(DuplicateRequestMiddleware, redis_client=None)

# Rate limiting
app.add_middleware(RateLimitMiddleware, redis_client=None)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
    allow_methods=settings.CORS_ALLOW_METHODS,
    allow_headers=settings.CORS_ALLOW_HEADERS,
)


@app.on_event("startup")
async def startup_event():
    """Initialize middleware with Redis client on startup."""
    try:
        redis_client = get_redis()
        # Update middleware with Redis client
        for middleware in app.user_middleware:
            if isinstance(middleware.cls, type):
                if middleware.cls.__name__ == "RateLimitMiddleware":
                    middleware.options["redis_client"] = redis_client
                elif middleware.cls.__name__ == "DuplicateRequestMiddleware":
                    middleware.options["redis_client"] = redis_client
                elif middleware.cls.__name__ == "DDoSProtectionMiddleware":
                    middleware.options["redis_client"] = redis_client
    except Exception as e:
        logger.warning(f"Could not initialize Redis for middleware: {e}")

# Include API routers
app.include_router(api_router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Phishing Detection System API",
        "version": "0.1.0",
        "docs": "/docs",
    }


@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint."""
    from fastapi import Response
    return Response(
        content=get_metrics(),
        media_type=get_metrics_content_type(),
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host=settings.HOST,
        port=settings.PORT,
        workers=settings.WORKERS,
        log_level=settings.LOG_LEVEL.lower(),
    )

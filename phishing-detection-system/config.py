"""Application configuration management."""

from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    WORKERS: int = 4

    # Database
    MONGODB_URL: str = "mongodb://localhost:27017"
    MONGODB_DB_NAME: str = "phishing_detection"
    MONGODB_TIMEOUT: int = 5000

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_TIMEOUT: int = 5

    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # API Keys
    GEMINI_API_KEY: str = ""
    MISP_URL: str = ""
    MISP_API_KEY: str = ""
    OTX_API_KEY: str = ""

    # Rate Limiting
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_PERIOD: int = 60

    # Analysis Configuration
    URL_ANALYSIS_TIMEOUT_MS: int = 100
    EMAIL_ANALYSIS_TIMEOUT_MS: int = 500
    VISUAL_ANALYSIS_TIMEOUT_MS: int = 30000
    CACHE_TTL_HOURS: int = 24

    # Threat Feed Scheduler
    THREAT_FEED_SCHEDULER_ENABLED: bool = True
    MISP_SYNC_INTERVAL_HOURS: int = 6
    OTX_SYNC_INTERVAL_HOURS: int = 6
    THREAT_FEED_INITIAL_SYNC_ON_STARTUP: bool = True

    # Logging
    LOG_FORMAT: str = "json"
    LOG_FILE: str = "logs/app.log"

    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:8080"]
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: List[str] = ["*"]
    CORS_ALLOW_HEADERS: List[str] = ["*"]

    # Distributed Tracing
    TRACING_ENABLED: bool = True
    SERVICE_NAME: str = "phishing-detection-api"
    JAEGER_HOST: str = "jaeger-agent"
    JAEGER_PORT: int = 6831
    OTLP_ENDPOINT: str = ""
    TRACING_SAMPLING_RATE: float = 0.1
    TRACING_CONSOLE_EXPORT: bool = False

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()

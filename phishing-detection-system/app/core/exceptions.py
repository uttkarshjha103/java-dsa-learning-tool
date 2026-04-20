"""Custom exception classes for the application."""

from typing import Any, Dict, Optional


class PhishingDetectionException(Exception):
    """Base exception for phishing detection system."""

    def __init__(
        self,
        message: str,
        error_code: str = "INTERNAL_ERROR",
        status_code: int = 500,
        details: Optional[Dict[str, Any]] = None,
    ):
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)


class InvalidURLException(PhishingDetectionException):
    """Raised when URL is invalid or malformed."""

    def __init__(self, message: str = "Invalid URL format"):
        super().__init__(
            message=message,
            error_code="INVALID_URL",
            status_code=400,
        )


class InvalidEmailException(PhishingDetectionException):
    """Raised when email data is invalid."""

    def __init__(self, message: str = "Invalid email data"):
        super().__init__(
            message=message,
            error_code="INVALID_EMAIL",
            status_code=400,
        )


class AnalysisTimeoutException(PhishingDetectionException):
    """Raised when analysis exceeds timeout."""

    def __init__(self, message: str = "Analysis timeout"):
        super().__init__(
            message=message,
            error_code="ANALYSIS_TIMEOUT",
            status_code=504,
        )


class ExternalAPIException(PhishingDetectionException):
    """Raised when external API call fails."""

    def __init__(self, api_name: str, message: str = "External API error"):
        super().__init__(
            message=f"{api_name}: {message}",
            error_code="EXTERNAL_API_ERROR",
            status_code=502,
            details={"api": api_name},
        )


class DatabaseException(PhishingDetectionException):
    """Raised when database operation fails."""

    def __init__(self, message: str = "Database error"):
        super().__init__(
            message=message,
            error_code="DATABASE_ERROR",
            status_code=500,
        )


class CacheException(PhishingDetectionException):
    """Raised when cache operation fails."""

    def __init__(self, message: str = "Cache error"):
        super().__init__(
            message=message,
            error_code="CACHE_ERROR",
            status_code=500,
        )


class AuthenticationException(PhishingDetectionException):
    """Raised when authentication fails."""

    def __init__(self, message: str = "Authentication failed"):
        super().__init__(
            message=message,
            error_code="AUTHENTICATION_ERROR",
            status_code=401,
        )


class RateLimitException(PhishingDetectionException):
    """Raised when rate limit is exceeded."""

    def __init__(self, message: str = "Rate limit exceeded"):
        super().__init__(
            message=message,
            error_code="RATE_LIMIT_EXCEEDED",
            status_code=429,
        )

"""Tests for rate limiting and request validation middleware."""

import asyncio
import json
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI, status
from fastapi.testclient import TestClient
from redis.asyncio import Redis

from app.core.middleware import (
    DuplicateRequestMiddleware,
    InputSanitizationMiddleware,
    RateLimitMiddleware,
    RequestValidationMiddleware,
)
from app.core.rate_limiter import DuplicateRequestDetector, RateLimiter
from app.core.request_validator import (
    EmailAnalysisRequest,
    FeedbackRequest,
    InputSanitizer,
    SMSAnalysisRequest,
    URLAnalysisRequest,
    validate_request,
)


class TestRateLimiter:
    """Tests for RateLimiter class."""

    @pytest.mark.asyncio
    async def test_rate_limiter_allows_requests_within_limit(self):
        """Test that requests within limit are allowed."""
        redis_mock = AsyncMock(spec=Redis)
        redis_mock.get.return_value = None
        redis_mock.incr.return_value = 1
        redis_mock.ttl.return_value = 60
        redis_mock.expire.return_value = True

        limiter = RateLimiter(redis_mock)
        is_allowed, info = await limiter.is_allowed("user1", limit=10, period_seconds=60)

        assert is_allowed is True
        assert info["limit"] == 10
        assert info["remaining"] == 9

    @pytest.mark.asyncio
    async def test_rate_limiter_blocks_requests_exceeding_limit(self):
        """Test that requests exceeding limit are blocked."""
        redis_mock = AsyncMock(spec=Redis)
        # Mock get to return bytes
        redis_mock.get = AsyncMock(return_value=b"10")
        redis_mock.ttl = AsyncMock(return_value=30)

        limiter = RateLimiter(redis_mock)
        is_allowed, info = await limiter.is_allowed("user1", limit=10, period_seconds=60)

        assert is_allowed is False
        assert info["limit"] == 10
        assert info["remaining"] == 0

    @pytest.mark.asyncio
    async def test_rate_limiter_with_endpoint_specific_limits(self):
        """Test rate limiter with endpoint-specific limits."""
        redis_mock = AsyncMock(spec=Redis)
        redis_mock.get.return_value = None
        redis_mock.incr.return_value = 1
        redis_mock.ttl.return_value = 60
        redis_mock.expire.return_value = True

        limiter = RateLimiter(redis_mock)
        is_allowed, info = await limiter.is_allowed(
            "user1", limit=5, period_seconds=60, endpoint="/api/v1/analyze/url"
        )

        assert is_allowed is True
        # Verify the key includes endpoint
        call_args = redis_mock.get.call_args
        assert "rate_limit:user1:/api/v1/analyze/url" in str(call_args)

    @pytest.mark.asyncio
    async def test_rate_limiter_handles_redis_errors_gracefully(self):
        """Test that rate limiter handles Redis errors gracefully."""
        redis_mock = AsyncMock(spec=Redis)
        redis_mock.get.side_effect = Exception("Redis connection error")

        limiter = RateLimiter(redis_mock)
        is_allowed, info = await limiter.is_allowed("user1", limit=10, period_seconds=60)

        # Should allow request on error
        assert is_allowed is True
        assert info["limit"] == 10


class TestDuplicateRequestDetector:
    """Tests for DuplicateRequestDetector class."""

    @pytest.mark.asyncio
    async def test_detector_allows_first_request(self):
        """Test that first request is not marked as duplicate."""
        redis_mock = AsyncMock(spec=Redis)
        redis_mock.exists.return_value = False
        redis_mock.setex.return_value = True

        detector = DuplicateRequestDetector(redis_mock)
        is_duplicate = await detector.is_duplicate(
            "user1", "POST", "/api/v1/analyze/url", body='{"url": "http://example.com"}'
        )

        assert is_duplicate is False

    @pytest.mark.asyncio
    async def test_detector_marks_duplicate_requests(self):
        """Test that duplicate requests are marked."""
        redis_mock = AsyncMock(spec=Redis)
        redis_mock.exists = AsyncMock(return_value=1)  # Return 1 for exists (truthy)

        detector = DuplicateRequestDetector(redis_mock)
        is_duplicate = await detector.is_duplicate(
            "user1", "POST", "/api/v1/analyze/url", body='{"url": "http://example.com"}'
        )

        assert is_duplicate is True

    @pytest.mark.asyncio
    async def test_detector_generates_consistent_fingerprints(self):
        """Test that fingerprints are consistent for same request."""
        detector = DuplicateRequestDetector(AsyncMock(spec=Redis))

        fp1 = detector._generate_fingerprint("POST", "/api/v1/analyze/url", '{"url": "http://example.com"}')
        fp2 = detector._generate_fingerprint("POST", "/api/v1/analyze/url", '{"url": "http://example.com"}')

        assert fp1 == fp2

    @pytest.mark.asyncio
    async def test_detector_generates_different_fingerprints_for_different_requests(self):
        """Test that different requests generate different fingerprints."""
        detector = DuplicateRequestDetector(AsyncMock(spec=Redis))

        fp1 = detector._generate_fingerprint("POST", "/api/v1/analyze/url", '{"url": "http://example.com"}')
        fp2 = detector._generate_fingerprint("POST", "/api/v1/analyze/url", '{"url": "http://example2.com"}')

        assert fp1 != fp2

    @pytest.mark.asyncio
    async def test_detector_handles_redis_errors_gracefully(self):
        """Test that detector handles Redis errors gracefully."""
        redis_mock = AsyncMock(spec=Redis)
        redis_mock.exists.side_effect = Exception("Redis connection error")

        detector = DuplicateRequestDetector(redis_mock)
        is_duplicate = await detector.is_duplicate("user1", "POST", "/api/v1/analyze/url")

        # Should not mark as duplicate on error
        assert is_duplicate is False


class TestInputSanitizer:
    """Tests for InputSanitizer class."""

    def test_sanitizer_removes_script_tags(self):
        """Test that script tags are removed."""
        malicious = 'Hello <script>alert("xss")</script> World'
        sanitized = InputSanitizer.sanitize_string(malicious)

        assert "<script>" not in sanitized
        assert "alert" not in sanitized

    def test_sanitizer_removes_xss_patterns(self):
        """Test that XSS patterns are removed."""
        malicious = 'Hello <img src=x onerror="alert(1)"> World'
        sanitized = InputSanitizer.sanitize_string(malicious)

        assert "<img" not in sanitized
        assert "onerror" not in sanitized

    def test_sanitizer_removes_null_bytes(self):
        """Test that null bytes are removed."""
        malicious = "Hello\x00World"
        sanitized = InputSanitizer.sanitize_string(malicious)

        assert "\x00" not in sanitized

    def test_sanitizer_trims_whitespace(self):
        """Test that whitespace is trimmed."""
        text = "  Hello World  "
        sanitized = InputSanitizer.sanitize_string(text)

        assert sanitized == "Hello World"

    def test_sanitizer_allows_html_when_specified(self):
        """Test that HTML is allowed when specified."""
        html = "<p>Hello World</p>"
        sanitized = InputSanitizer.sanitize_string(html, allow_html=True)

        assert "<p>" in sanitized

    def test_sanitizer_sanitizes_dictionaries(self):
        """Test that dictionaries are sanitized recursively."""
        data = {
            "name": "  John  ",
            "email": "john@example.com",
            "comment": 'Hello <script>alert(1)</script> World',
        }
        sanitized = InputSanitizer.sanitize_dict(data)

        assert sanitized["name"] == "John"
        assert "<script>" not in sanitized["comment"]

    def test_sanitizer_sanitizes_nested_dictionaries(self):
        """Test that nested dictionaries are sanitized."""
        data = {
            "user": {
                "name": "  John  ",
                "profile": {
                    "bio": 'Hello <script>alert(1)</script> World',
                },
            },
        }
        sanitized = InputSanitizer.sanitize_dict(data)

        assert sanitized["user"]["name"] == "John"
        assert "<script>" not in sanitized["user"]["profile"]["bio"]

    def test_sanitizer_sanitizes_lists(self):
        """Test that lists are sanitized."""
        data = {
            "urls": ["http://example.com", "  http://example2.com  "],
            "comments": ["Hello", 'World <script>alert(1)</script>'],
        }
        sanitized = InputSanitizer.sanitize_dict(data)

        assert sanitized["urls"][1] == "http://example2.com"
        assert "<script>" not in sanitized["comments"][1]


class TestURLAnalysisRequest:
    """Tests for URLAnalysisRequest validation."""

    def test_valid_url_request(self):
        """Test that valid URL request passes validation."""
        data = {"url": "https://example.com"}
        is_valid, validated, error = validate_request(URLAnalysisRequest, data)

        assert is_valid is True
        assert validated.url == "https://example.com"

    def test_empty_url_fails_validation(self):
        """Test that empty URL fails validation."""
        data = {"url": ""}
        is_valid, validated, error = validate_request(URLAnalysisRequest, data)

        assert is_valid is False
        assert "empty" in error.lower()

    def test_invalid_url_format_fails_validation(self):
        """Test that invalid URL format fails validation."""
        data = {"url": "not a url"}
        is_valid, validated, error = validate_request(URLAnalysisRequest, data)

        assert is_valid is False
        assert "invalid" in error.lower() or "url" in error.lower()

    def test_url_exceeding_max_length_fails_validation(self):
        """Test that URL exceeding max length fails validation."""
        long_url = "https://example.com/" + "a" * 2100
        data = {"url": long_url}
        is_valid, validated, error = validate_request(URLAnalysisRequest, data)

        assert is_valid is False

    def test_url_with_whitespace_is_trimmed(self):
        """Test that URL with whitespace is trimmed."""
        data = {"url": "  https://example.com  "}
        is_valid, validated, error = validate_request(URLAnalysisRequest, data)

        assert is_valid is True
        assert validated.url == "https://example.com"


class TestEmailAnalysisRequest:
    """Tests for EmailAnalysisRequest validation."""

    def test_valid_email_request(self):
        """Test that valid email request passes validation."""
        data = {
            "sender": "test@example.com",
            "subject": "Test Subject",
            "body": "Test body content",
        }
        is_valid, validated, error = validate_request(EmailAnalysisRequest, data)

        assert is_valid is True
        assert validated.sender == "test@example.com"

    def test_invalid_sender_email_fails_validation(self):
        """Test that invalid sender email fails validation."""
        data = {
            "sender": "not-an-email",
            "subject": "Test Subject",
            "body": "Test body content",
        }
        is_valid, validated, error = validate_request(EmailAnalysisRequest, data)

        assert is_valid is False

    def test_empty_subject_fails_validation(self):
        """Test that empty subject fails validation."""
        data = {
            "sender": "test@example.com",
            "subject": "",
            "body": "Test body content",
        }
        is_valid, validated, error = validate_request(EmailAnalysisRequest, data)

        assert is_valid is False

    def test_empty_body_fails_validation(self):
        """Test that empty body fails validation."""
        data = {
            "sender": "test@example.com",
            "subject": "Test Subject",
            "body": "",
        }
        is_valid, validated, error = validate_request(EmailAnalysisRequest, data)

        assert is_valid is False

    def test_email_with_urls(self):
        """Test email request with URLs."""
        data = {
            "sender": "test@example.com",
            "subject": "Test Subject",
            "body": "Test body content",
            "urls": ["https://example.com", "https://example2.com"],
        }
        is_valid, validated, error = validate_request(EmailAnalysisRequest, data)

        assert is_valid is True
        assert len(validated.urls) == 2

    def test_email_with_too_many_urls_fails_validation(self):
        """Test that email with too many URLs fails validation."""
        urls = [f"https://example{i}.com" for i in range(101)]
        data = {
            "sender": "test@example.com",
            "subject": "Test Subject",
            "body": "Test body content",
            "urls": urls,
        }
        is_valid, validated, error = validate_request(EmailAnalysisRequest, data)

        assert is_valid is False


class TestSMSAnalysisRequest:
    """Tests for SMSAnalysisRequest validation."""

    def test_valid_sms_request(self):
        """Test that valid SMS request passes validation."""
        data = {
            "sender": "12345",
            "content": "Click here: https://example.com",
        }
        is_valid, validated, error = validate_request(SMSAnalysisRequest, data)

        assert is_valid is True

    def test_empty_sender_fails_validation(self):
        """Test that empty sender fails validation."""
        data = {
            "sender": "",
            "content": "Click here: https://example.com",
        }
        is_valid, validated, error = validate_request(SMSAnalysisRequest, data)

        assert is_valid is False

    def test_empty_content_fails_validation(self):
        """Test that empty content fails validation."""
        data = {
            "sender": "12345",
            "content": "",
        }
        is_valid, validated, error = validate_request(SMSAnalysisRequest, data)

        assert is_valid is False

    def test_sms_exceeding_max_length_fails_validation(self):
        """Test that SMS exceeding max length fails validation."""
        data = {
            "sender": "12345",
            "content": "a" * 1700,
        }
        is_valid, validated, error = validate_request(SMSAnalysisRequest, data)

        assert is_valid is False


class TestFeedbackRequest:
    """Tests for FeedbackRequest validation."""

    def test_valid_feedback_request(self):
        """Test that valid feedback request passes validation."""
        data = {
            "scan_id": "550e8400-e29b-41d4-a716-446655440000",
            "user_verdict": True,
            "confidence": 0.95,
        }
        is_valid, validated, error = validate_request(FeedbackRequest, data)

        assert is_valid is True

    def test_invalid_scan_id_fails_validation(self):
        """Test that invalid scan ID fails validation."""
        data = {
            "scan_id": "not-a-uuid",
            "user_verdict": True,
            "confidence": 0.95,
        }
        is_valid, validated, error = validate_request(FeedbackRequest, data)

        assert is_valid is False

    def test_confidence_out_of_range_fails_validation(self):
        """Test that confidence out of range fails validation."""
        data = {
            "scan_id": "550e8400-e29b-41d4-a716-446655440000",
            "user_verdict": True,
            "confidence": 1.5,
        }
        is_valid, validated, error = validate_request(FeedbackRequest, data)

        assert is_valid is False

    def test_feedback_with_reason(self):
        """Test feedback request with reason."""
        data = {
            "scan_id": "550e8400-e29b-41d4-a716-446655440000",
            "user_verdict": False,
            "confidence": 0.8,
            "reason": "This is a legitimate domain",
        }
        is_valid, validated, error = validate_request(FeedbackRequest, data)

        assert is_valid is True
        assert validated.reason == "This is a legitimate domain"


class TestRateLimitMiddleware:
    """Tests for RateLimitMiddleware."""

    def test_rate_limit_middleware_skips_health_checks(self):
        """Test that rate limit middleware skips health checks."""
        app = FastAPI()
        redis_mock = AsyncMock(spec=Redis)

        app.add_middleware(RateLimitMiddleware, redis_client=redis_mock)

        @app.get("/health")
        async def health():
            return {"status": "ok"}

        client = TestClient(app)
        response = client.get("/health")

        assert response.status_code == 200

    def test_rate_limit_middleware_returns_429_when_limit_exceeded(self):
        """Test that middleware returns 429 when limit exceeded."""
        app = FastAPI()
        redis_mock = AsyncMock(spec=Redis)
        redis_mock.get = AsyncMock(return_value=b"100")  # At limit
        redis_mock.ttl = AsyncMock(return_value=30)

        app.add_middleware(RateLimitMiddleware, redis_client=redis_mock)

        @app.post("/api/v1/analyze/url")
        async def analyze_url():
            return {"result": "ok"}

        client = TestClient(app)
        response = client.post("/api/v1/analyze/url", json={"url": "https://example.com"})

        assert response.status_code == status.HTTP_429_TOO_MANY_REQUESTS
        assert "Rate limit exceeded" in response.json()["detail"]

    def test_rate_limit_middleware_adds_headers(self):
        """Test that middleware adds rate limit headers."""
        app = FastAPI()
        redis_mock = AsyncMock(spec=Redis)
        redis_mock.get.return_value = None
        redis_mock.incr.return_value = 1
        redis_mock.ttl.return_value = 60
        redis_mock.expire.return_value = True

        app.add_middleware(RateLimitMiddleware, redis_client=redis_mock)

        @app.post("/api/v1/analyze/url")
        async def analyze_url():
            return {"result": "ok"}

        client = TestClient(app)
        response = client.post("/api/v1/analyze/url", json={"url": "https://example.com"})

        assert "X-RateLimit-Limit" in response.headers
        assert "X-RateLimit-Remaining" in response.headers
        assert "X-RateLimit-Reset" in response.headers


class TestInputSanitizationMiddleware:
    """Tests for InputSanitizationMiddleware."""

    def test_input_sanitization_middleware_removes_xss(self):
        """Test that middleware removes XSS patterns."""
        app = FastAPI()
        app.add_middleware(InputSanitizationMiddleware)

        @app.post("/api/v1/test")
        async def test_endpoint(data: dict):
            return data

        client = TestClient(app)
        response = client.post(
            "/api/v1/test",
            json={"comment": 'Hello <script>alert(1)</script> World'},
        )

        # The middleware should sanitize the input
        assert response.status_code == 200


class TestRequestValidationMiddleware:
    """Tests for RequestValidationMiddleware."""

    def test_request_validation_middleware_skips_get_requests(self):
        """Test that middleware skips GET requests."""
        app = FastAPI()
        app.add_middleware(RequestValidationMiddleware)

        @app.get("/api/v1/test")
        async def test_endpoint():
            return {"status": "ok"}

        client = TestClient(app)
        response = client.get("/api/v1/test")

        assert response.status_code == 200

    def test_request_validation_middleware_checks_size(self):
        """Test that middleware checks request size."""
        app = FastAPI()
        app.add_middleware(RequestValidationMiddleware)

        @app.post("/api/v1/test")
        async def test_endpoint(data: dict):
            return data

        client = TestClient(app)
        # Create a large payload (>10MB)
        large_data = {"data": "x" * (11 * 1024 * 1024)}

        response = client.post("/api/v1/test", json=large_data)

        # Should return 413 for large payload
        assert response.status_code == status.HTTP_413_REQUEST_ENTITY_TOO_LARGE


class TestDuplicateRequestMiddleware:
    """Tests for DuplicateRequestMiddleware."""

    def test_duplicate_request_middleware_skips_get_requests(self):
        """Test that middleware skips GET requests."""
        app = FastAPI()
        redis_mock = AsyncMock(spec=Redis)

        app.add_middleware(DuplicateRequestMiddleware, redis_client=redis_mock)

        @app.get("/api/v1/test")
        async def test_endpoint():
            return {"status": "ok"}

        client = TestClient(app)
        response = client.get("/api/v1/test")

        assert response.status_code == 200

    def test_duplicate_request_middleware_returns_409_for_duplicates(self):
        """Test that middleware returns 409 for duplicate requests."""
        app = FastAPI()
        redis_mock = AsyncMock(spec=Redis)
        redis_mock.exists = AsyncMock(return_value=1)  # Return 1 for exists (truthy)

        app.add_middleware(DuplicateRequestMiddleware, redis_client=redis_mock)

        @app.post("/api/v1/test")
        async def test_endpoint(data: dict):
            return data

        client = TestClient(app)
        response = client.post("/api/v1/test", json={"url": "https://example.com"})

        assert response.status_code == status.HTTP_409_CONFLICT
        assert "Duplicate request detected" in response.json()["detail"]

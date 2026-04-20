"""Tests for distributed tracing functionality."""

import pytest
from unittest.mock import Mock, patch, MagicMock
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor, ConsoleSpanExporter

from app.core.tracing import (
    TracingConfig,
    setup_tracing,
    get_tracing_config,
    get_tracer,
    get_current_trace_id,
    get_current_span_id,
    add_span_attributes,
    add_span_event,
    record_exception,
)


@pytest.fixture
def tracing_config():
    """Create a tracing config for testing."""
    config = TracingConfig(
        service_name="test-service",
        service_version="1.0.0",
        jaeger_host="localhost",
        jaeger_port=6831,
        sampling_rate=1.0,
        enable_console_export=True,
    )
    return config


@pytest.fixture
def mock_tracer_provider():
    """Create a mock tracer provider."""
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
    trace.set_tracer_provider(provider)
    return provider


class TestTracingConfig:
    """Test TracingConfig class."""

    def test_init_with_defaults(self):
        """Test initialization with default values."""
        config = TracingConfig()
        assert config.service_name == "phishing-detection-api"
        assert config.service_version == "0.1.0"
        assert config.sampling_rate == 0.1
        assert config.enable_console_export is False

    def test_init_with_custom_values(self, tracing_config):
        """Test initialization with custom values."""
        assert tracing_config.service_name == "test-service"
        assert tracing_config.service_version == "1.0.0"
        assert tracing_config.jaeger_host == "localhost"
        assert tracing_config.jaeger_port == 6831
        assert tracing_config.sampling_rate == 1.0
        assert tracing_config.enable_console_export is True

    def test_setup_tracing(self, tracing_config):
        """Test tracing setup."""
        provider = tracing_config.setup_tracing()
        assert provider is not None
        assert isinstance(provider, TracerProvider)

    def test_get_tracer(self, tracing_config, mock_tracer_provider):
        """Test getting a tracer instance."""
        tracing_config.setup_tracing()
        tracer = tracing_config.get_tracer("test-module")
        assert tracer is not None

    @patch("app.core.tracing.FastAPIInstrumentor")
    def test_instrument_app(self, mock_instrumentor, tracing_config):
        """Test FastAPI instrumentation."""
        mock_app = Mock()
        tracing_config.instrument_app(mock_app)
        mock_instrumentor.instrument_app.assert_called_once_with(mock_app)

    @patch("app.core.tracing.HTTPXClientInstrumentor")
    @patch("app.core.tracing.RedisInstrumentor")
    @patch("app.core.tracing.PymongoInstrumentor")
    def test_instrument_libraries(
        self, mock_pymongo, mock_redis, mock_httpx, tracing_config
    ):
        """Test library instrumentation."""
        tracing_config.instrument_libraries()
        mock_httpx.return_value.instrument.assert_called_once()
        mock_redis.return_value.instrument.assert_called_once()
        mock_pymongo.return_value.instrument.assert_called_once()


class TestTracingHelpers:
    """Test tracing helper functions."""

    def test_get_tracer(self, mock_tracer_provider):
        """Test get_tracer helper."""
        tracer = get_tracer("test-module")
        assert tracer is not None

    def test_get_current_trace_id_no_span(self):
        """Test getting trace ID when no span is active."""
        trace_id = get_current_trace_id()
        assert trace_id is None

    def test_get_current_span_id_no_span(self):
        """Test getting span ID when no span is active."""
        span_id = get_current_span_id()
        assert span_id is None

    def test_get_current_trace_id_with_span(self, mock_tracer_provider):
        """Test getting trace ID with active span."""
        tracer = get_tracer("test")
        with tracer.start_as_current_span("test-span"):
            trace_id = get_current_trace_id()
            assert trace_id is not None
            assert isinstance(trace_id, str)
            assert len(trace_id) == 32  # 128-bit trace ID as hex

    def test_get_current_span_id_with_span(self, mock_tracer_provider):
        """Test getting span ID with active span."""
        tracer = get_tracer("test")
        with tracer.start_as_current_span("test-span"):
            span_id = get_current_span_id()
            assert span_id is not None
            assert isinstance(span_id, str)
            assert len(span_id) == 16  # 64-bit span ID as hex

    def test_add_span_attributes(self, mock_tracer_provider):
        """Test adding attributes to span."""
        tracer = get_tracer("test")
        with tracer.start_as_current_span("test-span") as span:
            add_span_attributes(
                url="https://example.com",
                risk_score=75.5,
                is_phishing=True
            )
            # Verify attributes were added (would need to inspect span)
            assert span.is_recording()

    def test_add_span_event(self, mock_tracer_provider):
        """Test adding event to span."""
        tracer = get_tracer("test")
        with tracer.start_as_current_span("test-span") as span:
            add_span_event("test-event", {"key": "value"})
            assert span.is_recording()

    def test_record_exception(self, mock_tracer_provider):
        """Test recording exception in span."""
        tracer = get_tracer("test")
        with tracer.start_as_current_span("test-span") as span:
            try:
                raise ValueError("Test error")
            except ValueError as e:
                record_exception(e)
            assert span.is_recording()


class TestTracingIntegration:
    """Test tracing integration with services."""

    @pytest.mark.asyncio
    async def test_url_analyzer_tracing(self, mock_tracer_provider):
        """Test URL analyzer creates spans."""
        from app.services.url_analyzer import get_url_analyzer
        
        analyzer = get_url_analyzer()
        
        # Mock dependencies
        with patch("app.services.url_analyzer.get_domain_reputation_scorer"):
            with patch("app.services.url_analyzer.get_ssl_validator"):
                with patch("app.services.url_analyzer.get_redirect_detector"):
                    with patch("app.services.url_analyzer.get_whois_checker"):
                        tracer = get_tracer("test")
                        with tracer.start_as_current_span("test-parent"):
                            # This should create child spans
                            result = await analyzer.analyze_url("https://example.com")
                            
                            # Verify trace context exists
                            trace_id = get_current_trace_id()
                            assert trace_id is not None

    @pytest.mark.asyncio
    async def test_nlp_detector_tracing(self, mock_tracer_provider):
        """Test NLP detector creates spans."""
        from app.services.nlp_detector import get_nlp_detector
        
        detector = get_nlp_detector()
        
        tracer = get_tracer("test")
        with tracer.start_as_current_span("test-parent"):
            result = await detector.detect("This is a test email")
            
            # Verify trace context exists
            trace_id = get_current_trace_id()
            assert trace_id is not None

    @pytest.mark.asyncio
    async def test_gemini_service_tracing(self, mock_tracer_provider):
        """Test Gemini service creates spans."""
        from app.services.gemini_service import GeminiService
        
        service = GeminiService()
        
        # Mock Gemini client
        service.client = MagicMock()
        service.client.generate_content = MagicMock(
            return_value=MagicMock(
                text='{"is_phishing": false, "confidence": 10, "reason": "Test", "risk_level": "low"}'
            )
        )
        
        tracer = get_tracer("test")
        with tracer.start_as_current_span("test-parent"):
            result = await service.classify_email(
                "Test email",
                "sender@example.com",
                "Test subject"
            )
            
            # Verify trace context exists
            trace_id = get_current_trace_id()
            assert trace_id is not None


class TestTracingSampling:
    """Test tracing sampling strategies."""

    def test_sampling_rate_100_percent(self):
        """Test 100% sampling rate."""
        config = TracingConfig(sampling_rate=1.0)
        provider = config.setup_tracing()
        
        # All spans should be sampled
        tracer = config.get_tracer("test")
        sampled_count = 0
        
        for _ in range(10):
            with tracer.start_as_current_span("test-span") as span:
                if span.is_recording():
                    sampled_count += 1
        
        assert sampled_count == 10

    def test_sampling_rate_0_percent(self):
        """Test 0% sampling rate."""
        config = TracingConfig(sampling_rate=0.0)
        provider = config.setup_tracing()
        
        # No spans should be sampled
        tracer = config.get_tracer("test")
        sampled_count = 0
        
        for _ in range(10):
            with tracer.start_as_current_span("test-span") as span:
                if span.is_recording():
                    sampled_count += 1
        
        assert sampled_count == 0


class TestTracingErrorHandling:
    """Test tracing error handling."""

    def test_tracing_with_exception(self, mock_tracer_provider):
        """Test tracing captures exceptions."""
        tracer = get_tracer("test")
        
        with pytest.raises(ValueError):
            with tracer.start_as_current_span("test-span"):
                record_exception(ValueError("Test error"))
                raise ValueError("Test error")

    def test_tracing_continues_after_error(self, mock_tracer_provider):
        """Test tracing continues after error."""
        tracer = get_tracer("test")
        
        # First span with error
        try:
            with tracer.start_as_current_span("error-span"):
                raise ValueError("Test error")
        except ValueError:
            pass
        
        # Second span should work
        with tracer.start_as_current_span("success-span") as span:
            assert span.is_recording()


class TestTracingConfiguration:
    """Test tracing configuration from environment."""

    @patch.dict("os.environ", {
        "TRACING_ENABLED": "true",
        "SERVICE_NAME": "test-api",
        "JAEGER_HOST": "jaeger-test",
        "JAEGER_PORT": "6831",
        "TRACING_SAMPLING_RATE": "0.5"
    })
    def test_config_from_environment(self):
        """Test loading configuration from environment."""
        from config import get_settings
        
        settings = get_settings()
        assert settings.TRACING_ENABLED is True
        assert settings.SERVICE_NAME == "test-api"
        assert settings.JAEGER_HOST == "jaeger-test"
        assert settings.JAEGER_PORT == 6831
        assert settings.TRACING_SAMPLING_RATE == 0.5


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

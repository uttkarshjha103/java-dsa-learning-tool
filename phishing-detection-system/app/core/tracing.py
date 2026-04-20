"""Distributed tracing configuration using OpenTelemetry."""

import logging
from typing import Optional

from opentelemetry import trace
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.instrumentation.pymongo import PymongoInstrumentor
from opentelemetry.instrumentation.redis import RedisInstrumentor
from opentelemetry.sdk.resources import Resource, SERVICE_NAME, SERVICE_VERSION
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter
from opentelemetry.sdk.trace.sampling import ParentBasedTraceIdRatio

from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class TracingConfig:
    """Configuration for distributed tracing."""
    
    def __init__(
        self,
        service_name: str = "phishing-detection-api",
        service_version: str = "0.1.0",
        jaeger_host: Optional[str] = None,
        jaeger_port: Optional[int] = None,
        otlp_endpoint: Optional[str] = None,
        sampling_rate: float = 0.1,
        enable_console_export: bool = False,
    ):
        """Initialize tracing configuration.
        
        Args:
            service_name: Name of the service
            service_version: Version of the service
            jaeger_host: Jaeger agent host
            jaeger_port: Jaeger agent port
            otlp_endpoint: OTLP endpoint for trace export
            sampling_rate: Sampling rate (0.0 to 1.0)
            enable_console_export: Enable console export for debugging
        """
        self.service_name = service_name
        self.service_version = service_version
        self.jaeger_host = jaeger_host or getattr(settings, "JAEGER_HOST", "localhost")
        self.jaeger_port = jaeger_port or getattr(settings, "JAEGER_PORT", 6831)
        self.otlp_endpoint = otlp_endpoint or getattr(settings, "OTLP_ENDPOINT", None)
        self.sampling_rate = sampling_rate
        self.enable_console_export = enable_console_export
        self._tracer_provider: Optional[TracerProvider] = None
    
    def setup_tracing(self) -> TracerProvider:
        """Setup OpenTelemetry tracing.
        
        Returns:
            TracerProvider instance
        """
        # Create resource with service information
        resource = Resource.create({
            SERVICE_NAME: self.service_name,
            SERVICE_VERSION: self.service_version,
        })
        
        # Create sampler (parent-based with trace ID ratio)
        sampler = ParentBasedTraceIdRatio(self.sampling_rate)
        
        # Create tracer provider
        self._tracer_provider = TracerProvider(
            resource=resource,
            sampler=sampler,
        )
        
        # Add Jaeger exporter
        try:
            jaeger_exporter = JaegerExporter(
                agent_host_name=self.jaeger_host,
                agent_port=self.jaeger_port,
            )
            self._tracer_provider.add_span_processor(
                BatchSpanProcessor(jaeger_exporter)
            )
            logger.info(
                f"Jaeger exporter configured: {self.jaeger_host}:{self.jaeger_port}"
            )
        except Exception as e:
            logger.warning(f"Failed to configure Jaeger exporter: {e}")
        
        # Add OTLP exporter if endpoint is configured
        if self.otlp_endpoint:
            try:
                otlp_exporter = OTLPSpanExporter(endpoint=self.otlp_endpoint)
                self._tracer_provider.add_span_processor(
                    BatchSpanProcessor(otlp_exporter)
                )
                logger.info(f"OTLP exporter configured: {self.otlp_endpoint}")
            except Exception as e:
                logger.warning(f"Failed to configure OTLP exporter: {e}")
        
        # Add console exporter for debugging
        if self.enable_console_export:
            console_exporter = ConsoleSpanExporter()
            self._tracer_provider.add_span_processor(
                BatchSpanProcessor(console_exporter)
            )
            logger.info("Console exporter enabled for debugging")
        
        # Set global tracer provider
        trace.set_tracer_provider(self._tracer_provider)
        
        logger.info(
            f"Tracing initialized: service={self.service_name}, "
            f"sampling_rate={self.sampling_rate}"
        )
        
        return self._tracer_provider
    
    def instrument_app(self, app) -> None:
        """Instrument FastAPI application.
        
        Args:
            app: FastAPI application instance
        """
        try:
            FastAPIInstrumentor.instrument_app(app)
            logger.info("FastAPI instrumentation enabled")
        except Exception as e:
            logger.error(f"Failed to instrument FastAPI: {e}")
    
    def instrument_libraries(self) -> None:
        """Instrument common libraries."""
        # Instrument httpx for external API calls
        try:
            HTTPXClientInstrumentor().instrument()
            logger.info("HTTPX instrumentation enabled")
        except Exception as e:
            logger.warning(f"Failed to instrument HTTPX: {e}")
        
        # Instrument Redis
        try:
            RedisInstrumentor().instrument()
            logger.info("Redis instrumentation enabled")
        except Exception as e:
            logger.warning(f"Failed to instrument Redis: {e}")
        
        # Instrument PyMongo
        try:
            PymongoInstrumentor().instrument()
            logger.info("PyMongo instrumentation enabled")
        except Exception as e:
            logger.warning(f"Failed to instrument PyMongo: {e}")
    
    def get_tracer(self, name: str) -> trace.Tracer:
        """Get a tracer instance.
        
        Args:
            name: Tracer name (usually module name)
            
        Returns:
            Tracer instance
        """
        return trace.get_tracer(name, self.service_version)
    
    def shutdown(self) -> None:
        """Shutdown tracing and flush remaining spans."""
        if self._tracer_provider:
            try:
                self._tracer_provider.shutdown()
                logger.info("Tracing shutdown complete")
            except Exception as e:
                logger.error(f"Error during tracing shutdown: {e}")


# Global tracing config instance
_tracing_config: Optional[TracingConfig] = None


def setup_tracing(
    service_name: str = "phishing-detection-api",
    service_version: str = "0.1.0",
    jaeger_host: Optional[str] = None,
    jaeger_port: Optional[int] = None,
    otlp_endpoint: Optional[str] = None,
    sampling_rate: float = 0.1,
    enable_console_export: bool = False,
) -> TracingConfig:
    """Setup distributed tracing.
    
    Args:
        service_name: Name of the service
        service_version: Version of the service
        jaeger_host: Jaeger agent host
        jaeger_port: Jaeger agent port
        otlp_endpoint: OTLP endpoint for trace export
        sampling_rate: Sampling rate (0.0 to 1.0)
        enable_console_export: Enable console export for debugging
        
    Returns:
        TracingConfig instance
    """
    global _tracing_config
    
    _tracing_config = TracingConfig(
        service_name=service_name,
        service_version=service_version,
        jaeger_host=jaeger_host,
        jaeger_port=jaeger_port,
        otlp_endpoint=otlp_endpoint,
        sampling_rate=sampling_rate,
        enable_console_export=enable_console_export,
    )
    
    _tracing_config.setup_tracing()
    _tracing_config.instrument_libraries()
    
    return _tracing_config


def get_tracing_config() -> Optional[TracingConfig]:
    """Get the global tracing config instance.
    
    Returns:
        TracingConfig instance or None if not initialized
    """
    return _tracing_config


def get_tracer(name: str) -> trace.Tracer:
    """Get a tracer instance.
    
    Args:
        name: Tracer name (usually module name)
        
    Returns:
        Tracer instance
    """
    if _tracing_config:
        return _tracing_config.get_tracer(name)
    return trace.get_tracer(name)


def get_current_trace_id() -> Optional[str]:
    """Get the current trace ID.
    
    Returns:
        Trace ID as hex string or None if no active span
    """
    span = trace.get_current_span()
    if span and span.get_span_context().is_valid:
        return format(span.get_span_context().trace_id, "032x")
    return None


def get_current_span_id() -> Optional[str]:
    """Get the current span ID.
    
    Returns:
        Span ID as hex string or None if no active span
    """
    span = trace.get_current_span()
    if span and span.get_span_context().is_valid:
        return format(span.get_span_context().span_id, "016x")
    return None


def add_span_attributes(**attributes) -> None:
    """Add attributes to the current span.
    
    Args:
        **attributes: Key-value pairs to add as span attributes
    """
    span = trace.get_current_span()
    if span and span.is_recording():
        for key, value in attributes.items():
            span.set_attribute(key, value)


def add_span_event(name: str, attributes: Optional[dict] = None) -> None:
    """Add an event to the current span.
    
    Args:
        name: Event name
        attributes: Optional event attributes
    """
    span = trace.get_current_span()
    if span and span.is_recording():
        span.add_event(name, attributes=attributes or {})


def record_exception(exception: Exception) -> None:
    """Record an exception in the current span.
    
    Args:
        exception: Exception to record
    """
    span = trace.get_current_span()
    if span and span.is_recording():
        span.record_exception(exception)

"""Logging configuration for the application."""

import json
import logging
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

from config import get_settings

settings = get_settings()

# Import tracing utilities (will be None if tracing not initialized)
try:
    from app.core.tracing import get_current_trace_id, get_current_span_id
except ImportError:
    def get_current_trace_id():
        return None
    def get_current_span_id():
        return None


class PIIRedactor:
    """Redact PII from log messages."""
    
    # Regex patterns for PII detection
    EMAIL_PATTERN = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b')
    PHONE_PATTERN = re.compile(r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b')
    CC_PATTERN = re.compile(r'\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b')
    SSN_PATTERN = re.compile(r'\b\d{3}-\d{2}-\d{4}\b')
    IP_PATTERN = re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}\b')
    
    @classmethod
    def redact(cls, message: str) -> str:
        """Redact PII from message."""
        if not message:
            return message
            
        message = cls.EMAIL_PATTERN.sub('[EMAIL_REDACTED]', message)
        message = cls.PHONE_PATTERN.sub('[PHONE_REDACTED]', message)
        message = cls.CC_PATTERN.sub('[CC_REDACTED]', message)
        message = cls.SSN_PATTERN.sub('[SSN_REDACTED]', message)
        # Keep partial IP for debugging (redact last octet)
        message = cls.IP_PATTERN.sub(lambda m: '.'.join(m.group().split('.')[:3] + ['XXX']), message)
        
        return message


class JSONFormatter(logging.Formatter):
    """JSON formatter for structured logging with PII redaction."""

    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON."""
        # Redact PII from message
        message = PIIRedactor.redact(record.getMessage())
        
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": message,
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        
        # Add trace context for correlation
        trace_id = get_current_trace_id()
        span_id = get_current_span_id()
        if trace_id:
            log_data["trace_id"] = trace_id
        if span_id:
            log_data["span_id"] = span_id

        # Add exception info if present
        if record.exc_info:
            exception_text = self.formatException(record.exc_info)
            log_data["exception"] = PIIRedactor.redact(exception_text)

        # Add custom fields from extra
        if hasattr(record, "user_id"):
            log_data["user_id"] = record.user_id

        if hasattr(record, "request_id"):
            log_data["request_id"] = record.request_id

        if hasattr(record, "path"):
            log_data["path"] = record.path

        if hasattr(record, "method"):
            log_data["method"] = record.method

        if hasattr(record, "status_code"):
            log_data["status_code"] = record.status_code

        if hasattr(record, "duration_ms"):
            log_data["duration_ms"] = record.duration_ms

        if hasattr(record, "error"):
            log_data["error"] = PIIRedactor.redact(str(record.error))

        if hasattr(record, "traceback"):
            log_data["traceback"] = PIIRedactor.redact(str(record.traceback))
        
        # Add external API call metadata
        if hasattr(record, "external_api"):
            log_data["external_api"] = record.external_api
        
        if hasattr(record, "api_endpoint"):
            log_data["api_endpoint"] = record.api_endpoint

        # Add any other extra fields
        for key, value in record.__dict__.items():
            if key not in [
                "name",
                "msg",
                "args",
                "created",
                "filename",
                "funcName",
                "levelname",
                "levelno",
                "lineno",
                "module",
                "msecs",
                "message",
                "pathname",
                "process",
                "processName",
                "relativeCreated",
                "thread",
                "threadName",
                "exc_info",
                "exc_text",
                "stack_info",
                "user_id",
                "request_id",
                "path",
                "method",
                "status_code",
                "duration_ms",
                "error",
                "traceback",
                "external_api",
                "api_endpoint",
                "trace_id",
                "span_id",
            ]:
                if not key.startswith("_"):
                    log_data[key] = PIIRedactor.redact(str(value))

        return json.dumps(log_data)


class PlainFormatter(logging.Formatter):
    """Plain text formatter for console output."""

    def format(self, record: logging.LogRecord) -> str:
        """Format log record as plain text."""
        timestamp = datetime.fromtimestamp(record.created).isoformat()
        return (
            f"{timestamp} - {record.name} - {record.levelname} - {record.getMessage()}"
        )


def setup_logging(
    log_level: Optional[str] = None,
    log_format: Optional[str] = None,
    log_file: Optional[str] = None,
) -> None:
    """Configure application logging.
    
    Args:
        log_level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_format: Log format (json or plain)
        log_file: Path to log file
    """
    # Use provided values or fall back to settings
    level = log_level or settings.LOG_LEVEL
    fmt = log_format or settings.LOG_FORMAT
    file_path = log_file or settings.LOG_FILE

    # Create logs directory if it doesn't exist
    log_dir = Path(file_path).parent
    log_dir.mkdir(parents=True, exist_ok=True)

    # Get root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    # Remove existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)

    if fmt == "json":
        formatter = JSONFormatter()
    else:
        formatter = PlainFormatter()

    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # File handler
    file_handler = logging.FileHandler(file_path)
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)

    # Error file handler (for errors and above)
    error_file_path = str(Path(file_path).parent / "error.log")
    error_handler = logging.FileHandler(error_file_path)
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(formatter)
    root_logger.addHandler(error_handler)


def get_logger(name: str) -> logging.Logger:
    """Get a logger instance.
    
    Args:
        name: Logger name
        
    Returns:
        Logger instance
    """
    return logging.getLogger(name)

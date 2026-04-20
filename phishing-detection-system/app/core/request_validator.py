"""Request validation and sanitization for API endpoints."""

import logging
import re
from typing import Any, Dict, Optional

from pydantic import BaseModel, field_validator, ValidationError

logger = logging.getLogger(__name__)


class URLAnalysisRequest(BaseModel):
    """Request model for URL analysis endpoint."""
    
    url: str
    context: Optional[Dict[str, Any]] = None
    
    @field_validator('url', mode='before')
    @classmethod
    def strip_url(cls, v: str) -> str:
        """Strip whitespace from URL."""
        if isinstance(v, str):
            return v.strip()
        return v
    
    @field_validator('url')
    @classmethod
    def validate_url(cls, v: str) -> str:
        """Validate URL format."""
        if not v or len(v) == 0:
            raise ValueError("URL cannot be empty")
        
        if len(v) > 2048:
            raise ValueError("URL exceeds maximum length of 2048 characters")
        
        # Basic URL validation
        url_pattern = r'^https?://[^\s/$.?#].[^\s]*$'
        if not re.match(url_pattern, v, re.IGNORECASE):
            raise ValueError("Invalid URL format")
        
        return v


class EmailAnalysisRequest(BaseModel):
    """Request model for email analysis endpoint."""
    
    sender: str
    subject: str
    body: str
    html_body: Optional[str] = None
    urls: Optional[list[str]] = None
    
    @field_validator('sender')
    @classmethod
    def validate_sender(cls, v: str) -> str:
        """Validate sender email format."""
        if not v or len(v) == 0:
            raise ValueError("Sender cannot be empty")
        
        if len(v) > 254:
            raise ValueError("Sender exceeds maximum length")
        
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, v):
            raise ValueError("Invalid email format")
        
        return v.strip()
    
    @field_validator('subject')
    @classmethod
    def validate_subject(cls, v: str) -> str:
        """Validate email subject."""
        if not v or len(v) == 0:
            raise ValueError("Subject cannot be empty")
        
        if len(v) > 998:
            raise ValueError("Subject exceeds maximum length")
        
        return v.strip()
    
    @field_validator('body')
    @classmethod
    def validate_body(cls, v: str) -> str:
        """Validate email body."""
        if not v or len(v) == 0:
            raise ValueError("Body cannot be empty")
        
        if len(v) > 1000000:  # 1MB limit
            raise ValueError("Body exceeds maximum length")
        
        return v.strip()
    
    @field_validator('urls')
    @classmethod
    def validate_urls(cls, v: Optional[list[str]]) -> Optional[list[str]]:
        """Validate URLs in email."""
        if v is None:
            return v
        
        if len(v) > 100:
            raise ValueError("Too many URLs in email (max 100)")
        
        url_pattern = r'^https?://[^\s/$.?#].[^\s]*$'
        for url in v:
            if not re.match(url_pattern, url, re.IGNORECASE):
                raise ValueError(f"Invalid URL format: {url}")
        
        return v


class SMSAnalysisRequest(BaseModel):
    """Request model for SMS analysis endpoint."""
    
    sender: str
    content: str
    
    @field_validator('sender')
    @classmethod
    def validate_sender(cls, v: str) -> str:
        """Validate SMS sender."""
        if not v or len(v) == 0:
            raise ValueError("Sender cannot be empty")
        
        if len(v) > 20:
            raise ValueError("Sender exceeds maximum length")
        
        return v.strip()
    
    @field_validator('content')
    @classmethod
    def validate_content(cls, v: str) -> str:
        """Validate SMS content."""
        if not v or len(v) == 0:
            raise ValueError("Content cannot be empty")
        
        if len(v) > 1600:  # SMS limit
            raise ValueError("Content exceeds maximum length")
        
        return v.strip()


class FeedbackRequest(BaseModel):
    """Request model for user feedback endpoint."""
    
    scan_id: str
    user_verdict: bool
    confidence: float
    reason: Optional[str] = None
    
    @field_validator('scan_id')
    @classmethod
    def validate_scan_id(cls, v: str) -> str:
        """Validate scan ID."""
        if not v or len(v) == 0:
            raise ValueError("Scan ID cannot be empty")
        
        if len(v) > 100:
            raise ValueError("Scan ID exceeds maximum length")
        
        # UUID format validation
        uuid_pattern = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
        if not re.match(uuid_pattern, v, re.IGNORECASE):
            raise ValueError("Invalid scan ID format")
        
        return v.strip()
    
    @field_validator('confidence')
    @classmethod
    def validate_confidence(cls, v: float) -> float:
        """Validate confidence score."""
        if not isinstance(v, (int, float)):
            raise ValueError("Confidence must be a number")
        
        if v < 0 or v > 1:
            raise ValueError("Confidence must be between 0 and 1")
        
        return float(v)
    
    @field_validator('reason')
    @classmethod
    def validate_reason(cls, v: Optional[str]) -> Optional[str]:
        """Validate feedback reason."""
        if v is None:
            return v
        
        if len(v) > 1000:
            raise ValueError("Reason exceeds maximum length")
        
        return v.strip()


class InputSanitizer:
    """Sanitize user input to prevent injection attacks."""
    
    # Patterns for dangerous content
    SCRIPT_PATTERN = re.compile(r'<script[^>]*>.*?</script>', re.IGNORECASE | re.DOTALL)
    SQL_INJECTION_PATTERN = re.compile(
        r"(\b(UNION|SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|EXEC|EXECUTE)\b|'.*OR.*'.*=.*')",
        re.IGNORECASE
    )
    XSS_PATTERN = re.compile(r'<[^>]*>', re.IGNORECASE)
    NOSQL_INJECTION_PATTERN = re.compile(r'(\$where|\$ne|\$gt|\$lt|\$regex|\$or|\$and)', re.IGNORECASE)
    COMMAND_INJECTION_PATTERN = re.compile(r'[;&|`$(){}[\]<>]')
    PATH_TRAVERSAL_PATTERN = re.compile(r'\.\.[/\\]')
    
    @staticmethod
    def sanitize_string(value: str, allow_html: bool = False) -> str:
        """Sanitize string input.
        
        Args:
            value: String to sanitize
            allow_html: Whether to allow HTML tags
            
        Returns:
            Sanitized string
        """
        if not isinstance(value, str):
            return str(value)
        
        # Remove script tags
        value = InputSanitizer.SCRIPT_PATTERN.sub('', value)
        
        # Remove XSS patterns if HTML not allowed
        if not allow_html:
            value = InputSanitizer.XSS_PATTERN.sub('', value)
        
        # Remove null bytes
        value = value.replace('\x00', '')
        
        # Remove NoSQL injection patterns
        value = InputSanitizer.NOSQL_INJECTION_PATTERN.sub('', value)
        
        # Remove path traversal patterns
        value = InputSanitizer.PATH_TRAVERSAL_PATTERN.sub('', value)
        
        # Trim whitespace
        value = value.strip()
        
        return value
    
    @staticmethod
    def validate_no_injection(value: str) -> bool:
        """Check if string contains injection patterns.
        
        Args:
            value: String to check
            
        Returns:
            True if safe, False if contains injection patterns
        """
        if InputSanitizer.SQL_INJECTION_PATTERN.search(value):
            logger.warning(f"SQL injection pattern detected in input")
            return False
        
        if InputSanitizer.NOSQL_INJECTION_PATTERN.search(value):
            logger.warning(f"NoSQL injection pattern detected in input")
            return False
        
        if InputSanitizer.COMMAND_INJECTION_PATTERN.search(value):
            logger.warning(f"Command injection pattern detected in input")
            return False
        
        return True
    
    @staticmethod
    def sanitize_dict(data: Dict[str, Any], allow_html: bool = False) -> Dict[str, Any]:
        """Sanitize dictionary input.
        
        Args:
            data: Dictionary to sanitize
            allow_html: Whether to allow HTML tags
            
        Returns:
            Sanitized dictionary
        """
        sanitized = {}
        
        for key, value in data.items():
            if isinstance(value, str):
                sanitized[key] = InputSanitizer.sanitize_string(value, allow_html)
            elif isinstance(value, dict):
                sanitized[key] = InputSanitizer.sanitize_dict(value, allow_html)
            elif isinstance(value, list):
                sanitized[key] = [
                    InputSanitizer.sanitize_string(item, allow_html) if isinstance(item, str) else item
                    for item in value
                ]
            else:
                sanitized[key] = value
        
        return sanitized


def validate_request(request_model: type[BaseModel], data: Dict[str, Any]) -> tuple[bool, Optional[BaseModel], Optional[str]]:
    """Validate request data against Pydantic model.
    
    Args:
        request_model: Pydantic model class
        data: Request data to validate
        
    Returns:
        Tuple of (is_valid, validated_data, error_message)
    """
    try:
        validated = request_model(**data)
        return True, validated, None
    except ValidationError as e:
        error_message = "; ".join([f"{err['loc'][0]}: {err['msg']}" for err in e.errors()])
        logger.warning(f"Request validation failed: {error_message}")
        return False, None, error_message
    except Exception as e:
        logger.error(f"Unexpected validation error: {e}")
        return False, None, "Invalid request format"

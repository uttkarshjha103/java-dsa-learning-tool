"""Audit logging for sensitive operations and security events."""

import json
import logging
from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional

from app.core.config import get_mongodb

logger = logging.getLogger(__name__)


class AuditEventType(Enum):
    """Types of audit events."""
    
    # Authentication events
    LOGIN_SUCCESS = "login_success"
    LOGIN_FAILURE = "login_failure"
    LOGOUT = "logout"
    TOKEN_REFRESH = "token_refresh"
    PASSWORD_CHANGE = "password_change"
    
    # Authorization events
    ACCESS_DENIED = "access_denied"
    PERMISSION_CHANGE = "permission_change"
    
    # Data access events
    DATA_READ = "data_read"
    DATA_CREATE = "data_create"
    DATA_UPDATE = "data_update"
    DATA_DELETE = "data_delete"
    
    # Security events
    CSRF_VIOLATION = "csrf_violation"
    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"
    WAF_BLOCK = "waf_block"
    INJECTION_ATTEMPT = "injection_attempt"
    SUSPICIOUS_ACTIVITY = "suspicious_activity"
    IP_BANNED = "ip_banned"
    
    # API key events
    API_KEY_CREATED = "api_key_created"
    API_KEY_REVOKED = "api_key_revoked"
    API_KEY_ROTATED = "api_key_rotated"
    
    # Analysis events
    URL_ANALYSIS = "url_analysis"
    EMAIL_ANALYSIS = "email_analysis"
    SMS_ANALYSIS = "sms_analysis"
    PHISHING_DETECTED = "phishing_detected"
    PHISHING_REPORTED = "phishing_reported"
    
    # Configuration events
    CONFIG_CHANGE = "config_change"
    THREAT_FEED_SYNC = "threat_feed_sync"
    MODEL_UPDATE = "model_update"


class AuditSeverity(Enum):
    """Severity levels for audit events."""
    
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AuditLogger:
    """Logger for audit events with MongoDB persistence."""
    
    def __init__(self):
        """Initialize audit logger."""
        self.collection_name = "audit_logs"
    
    async def log_event(
        self,
        event_type: AuditEventType,
        severity: AuditSeverity,
        user_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        resource: Optional[str] = None,
        action: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        success: bool = True,
        error_message: Optional[str] = None,
    ) -> str:
        """Log an audit event.
        
        Args:
            event_type: Type of audit event
            severity: Severity level
            user_id: User identifier
            ip_address: Client IP address
            user_agent: User agent string
            resource: Resource being accessed
            action: Action being performed
            details: Additional event details
            success: Whether the action was successful
            error_message: Error message if action failed
            
        Returns:
            Audit log ID
        """
        try:
            # Create audit log entry
            audit_entry = {
                "event_type": event_type.value,
                "severity": severity.value,
                "timestamp": datetime.utcnow(),
                "user_id": user_id,
                "ip_address": ip_address,
                "user_agent": user_agent,
                "resource": resource,
                "action": action,
                "success": success,
                "error_message": error_message,
                "details": details or {},
            }
            
            # Log to application logger
            log_message = self._format_log_message(audit_entry)
            if severity == AuditSeverity.CRITICAL:
                logger.critical(log_message)
            elif severity == AuditSeverity.ERROR:
                logger.error(log_message)
            elif severity == AuditSeverity.WARNING:
                logger.warning(log_message)
            else:
                logger.info(log_message)
            
            # Store in MongoDB
            db_manager = get_mongodb()
            if db_manager and db_manager.db:
                collection = db_manager.db[self.collection_name]
                result = await collection.insert_one(audit_entry)
                return str(result.inserted_id)
            
            return "no-db"
            
        except Exception as e:
            logger.error(f"Failed to log audit event: {e}")
            return "error"
    
    def _format_log_message(self, audit_entry: Dict[str, Any]) -> str:
        """Format audit entry for logging.
        
        Args:
            audit_entry: Audit entry dictionary
            
        Returns:
            Formatted log message
        """
        parts = [
            f"AUDIT: {audit_entry['event_type']}",
            f"severity={audit_entry['severity']}",
        ]
        
        if audit_entry.get('user_id'):
            parts.append(f"user={audit_entry['user_id']}")
        
        if audit_entry.get('ip_address'):
            parts.append(f"ip={audit_entry['ip_address']}")
        
        if audit_entry.get('resource'):
            parts.append(f"resource={audit_entry['resource']}")
        
        if audit_entry.get('action'):
            parts.append(f"action={audit_entry['action']}")
        
        parts.append(f"success={audit_entry['success']}")
        
        if audit_entry.get('error_message'):
            parts.append(f"error={audit_entry['error_message']}")
        
        return " | ".join(parts)
    
    async def log_authentication(
        self,
        event_type: AuditEventType,
        user_id: Optional[str],
        ip_address: str,
        user_agent: str,
        success: bool,
        error_message: Optional[str] = None,
    ) -> str:
        """Log authentication event.
        
        Args:
            event_type: Authentication event type
            user_id: User identifier
            ip_address: Client IP address
            user_agent: User agent string
            success: Whether authentication was successful
            error_message: Error message if failed
            
        Returns:
            Audit log ID
        """
        severity = AuditSeverity.INFO if success else AuditSeverity.WARNING
        
        return await self.log_event(
            event_type=event_type,
            severity=severity,
            user_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            resource="authentication",
            action="authenticate",
            success=success,
            error_message=error_message,
        )
    
    async def log_security_event(
        self,
        event_type: AuditEventType,
        ip_address: str,
        user_agent: str,
        details: Dict[str, Any],
        severity: AuditSeverity = AuditSeverity.WARNING,
    ) -> str:
        """Log security event.
        
        Args:
            event_type: Security event type
            ip_address: Client IP address
            user_agent: User agent string
            details: Event details
            severity: Severity level
            
        Returns:
            Audit log ID
        """
        return await self.log_event(
            event_type=event_type,
            severity=severity,
            ip_address=ip_address,
            user_agent=user_agent,
            resource="security",
            action="security_check",
            success=False,
            details=details,
        )
    
    async def log_data_access(
        self,
        action: str,
        resource: str,
        user_id: str,
        ip_address: str,
        details: Optional[Dict[str, Any]] = None,
        success: bool = True,
    ) -> str:
        """Log data access event.
        
        Args:
            action: Action performed (read, create, update, delete)
            resource: Resource accessed
            user_id: User identifier
            ip_address: Client IP address
            details: Additional details
            success: Whether action was successful
            
        Returns:
            Audit log ID
        """
        event_type_map = {
            "read": AuditEventType.DATA_READ,
            "create": AuditEventType.DATA_CREATE,
            "update": AuditEventType.DATA_UPDATE,
            "delete": AuditEventType.DATA_DELETE,
        }
        
        event_type = event_type_map.get(action.lower(), AuditEventType.DATA_READ)
        severity = AuditSeverity.INFO if success else AuditSeverity.ERROR
        
        return await self.log_event(
            event_type=event_type,
            severity=severity,
            user_id=user_id,
            ip_address=ip_address,
            resource=resource,
            action=action,
            details=details,
            success=success,
        )
    
    async def log_analysis(
        self,
        analysis_type: str,
        user_id: str,
        ip_address: str,
        target: str,
        result: Dict[str, Any],
        phishing_detected: bool = False,
    ) -> str:
        """Log analysis event.
        
        Args:
            analysis_type: Type of analysis (url, email, sms)
            user_id: User identifier
            ip_address: Client IP address
            target: Target being analyzed
            result: Analysis result
            phishing_detected: Whether phishing was detected
            
        Returns:
            Audit log ID
        """
        event_type_map = {
            "url": AuditEventType.URL_ANALYSIS,
            "email": AuditEventType.EMAIL_ANALYSIS,
            "sms": AuditEventType.SMS_ANALYSIS,
        }
        
        event_type = event_type_map.get(analysis_type.lower(), AuditEventType.URL_ANALYSIS)
        
        if phishing_detected:
            event_type = AuditEventType.PHISHING_DETECTED
        
        return await self.log_event(
            event_type=event_type,
            severity=AuditSeverity.INFO,
            user_id=user_id,
            ip_address=ip_address,
            resource=f"{analysis_type}_analysis",
            action="analyze",
            details={
                "target": target,
                "result": result,
                "phishing_detected": phishing_detected,
            },
            success=True,
        )
    
    async def query_audit_logs(
        self,
        event_type: Optional[AuditEventType] = None,
        user_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: int = 100,
    ) -> list:
        """Query audit logs.
        
        Args:
            event_type: Filter by event type
            user_id: Filter by user ID
            ip_address: Filter by IP address
            start_time: Filter by start time
            end_time: Filter by end time
            limit: Maximum number of results
            
        Returns:
            List of audit log entries
        """
        try:
            db_manager = get_mongodb()
            if not db_manager or not db_manager.db:
                return []
            
            collection = db_manager.db[self.collection_name]
            
            # Build query
            query = {}
            if event_type:
                query["event_type"] = event_type.value
            if user_id:
                query["user_id"] = user_id
            if ip_address:
                query["ip_address"] = ip_address
            if start_time or end_time:
                query["timestamp"] = {}
                if start_time:
                    query["timestamp"]["$gte"] = start_time
                if end_time:
                    query["timestamp"]["$lte"] = end_time
            
            # Execute query
            cursor = collection.find(query).sort("timestamp", -1).limit(limit)
            results = await cursor.to_list(length=limit)
            
            return results
            
        except Exception as e:
            logger.error(f"Failed to query audit logs: {e}")
            return []


# Global audit logger instance
_audit_logger: Optional[AuditLogger] = None


def get_audit_logger() -> AuditLogger:
    """Get global audit logger instance.
    
    Returns:
        AuditLogger instance
    """
    global _audit_logger
    if _audit_logger is None:
        _audit_logger = AuditLogger()
    return _audit_logger

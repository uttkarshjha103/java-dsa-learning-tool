"""Security audit and management endpoints."""

import logging
from typing import Dict, Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.core.audit_logger import get_audit_logger, AuditEventType, AuditSeverity
from app.core.security_audit import run_security_audit
from app.models.user import User, UserRole
from app.api.v1.endpoints.auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter()


class SecurityAuditRequest(BaseModel):
    """Request model for security audit."""
    
    base_url: str


class AuditLogQuery(BaseModel):
    """Request model for querying audit logs."""
    
    event_type: str | None = None
    user_id: str | None = None
    ip_address: str | None = None
    limit: int = 100


@router.post("/audit/run", response_model=Dict[str, Any])
async def run_audit(
    request: SecurityAuditRequest,
    current_user: User = Depends(get_current_user),
):
    """Run security audit on the application.
    
    Requires admin role.
    
    Args:
        request: Security audit request
        current_user: Current authenticated user
        
    Returns:
        Audit results
    """
    # Check if user is admin
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin role required for security audit",
        )
    
    try:
        # Run security audit
        result = await run_security_audit(request.base_url)
        
        # Log audit event
        audit_logger = get_audit_logger()
        await audit_logger.log_event(
            event_type=AuditEventType.CONFIG_CHANGE,
            severity=AuditSeverity.INFO,
            user_id=str(current_user.id),
            resource="security_audit",
            action="run_audit",
            details={"base_url": request.base_url},
            success=True,
        )
        
        return result
    
    except Exception as e:
        logger.error(f"Error running security audit: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to run security audit: {str(e)}",
        )


@router.post("/audit/logs/query", response_model=Dict[str, Any])
async def query_audit_logs(
    query: AuditLogQuery,
    current_user: User = Depends(get_current_user),
):
    """Query audit logs.
    
    Requires admin role.
    
    Args:
        query: Audit log query parameters
        current_user: Current authenticated user
        
    Returns:
        Audit log entries
    """
    # Check if user is admin
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin role required to query audit logs",
        )
    
    try:
        audit_logger = get_audit_logger()
        
        # Convert event_type string to enum if provided
        event_type_enum = None
        if query.event_type:
            try:
                event_type_enum = AuditEventType(query.event_type)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid event type: {query.event_type}",
                )
        
        # Query audit logs
        logs = await audit_logger.query_audit_logs(
            event_type=event_type_enum,
            user_id=query.user_id,
            ip_address=query.ip_address,
            limit=query.limit,
        )
        
        return {
            "total": len(logs),
            "logs": logs,
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error querying audit logs: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to query audit logs: {str(e)}",
        )


@router.get("/audit/summary", response_model=Dict[str, Any])
async def get_audit_summary(
    current_user: User = Depends(get_current_user),
):
    """Get audit log summary.
    
    Requires admin role.
    
    Args:
        current_user: Current authenticated user
        
    Returns:
        Audit summary
    """
    # Check if user is admin
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin role required to view audit summary",
        )
    
    try:
        audit_logger = get_audit_logger()
        
        # Get recent logs
        recent_logs = await audit_logger.query_audit_logs(limit=1000)
        
        # Calculate summary statistics
        event_counts = {}
        severity_counts = {
            "info": 0,
            "warning": 0,
            "error": 0,
            "critical": 0,
        }
        
        for log in recent_logs:
            event_type = log.get("event_type", "unknown")
            event_counts[event_type] = event_counts.get(event_type, 0) + 1
            
            severity = log.get("severity", "info")
            severity_counts[severity] = severity_counts.get(severity, 0) + 1
        
        return {
            "total_events": len(recent_logs),
            "event_counts": event_counts,
            "severity_counts": severity_counts,
        }
    
    except Exception as e:
        logger.error(f"Error getting audit summary: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get audit summary: {str(e)}",
        )

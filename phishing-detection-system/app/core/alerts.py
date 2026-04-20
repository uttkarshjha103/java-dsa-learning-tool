"""Alert configuration and management for critical events."""

import logging
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Callable, Dict, List, Optional, Any

from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class AlertSeverity(str, Enum):
    """Alert severity levels."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AlertType(str, Enum):
    """Types of alerts."""

    HIGH_ERROR_RATE = "high_error_rate"
    HIGH_RESPONSE_TIME = "high_response_time"
    LOW_CACHE_HIT_RATE = "low_cache_hit_rate"
    DATABASE_CONNECTION_FAILURE = "database_connection_failure"
    EXTERNAL_API_FAILURE = "external_api_failure"
    THREAT_FEED_SYNC_FAILURE = "threat_feed_sync_failure"
    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"
    AUTHENTICATION_FAILURE = "authentication_failure"
    MALICIOUS_PATTERN_DETECTED = "malicious_pattern_detected"


@dataclass
class Alert:
    """Alert event."""

    alert_type: AlertType
    severity: AlertSeverity
    message: str
    timestamp: datetime
    metadata: Dict[str, Any]
    acknowledged: bool = False

    def to_dict(self) -> Dict[str, Any]:
        """Convert alert to dictionary.
        
        Returns:
            Dictionary representation of alert
        """
        return {
            "alert_type": self.alert_type.value,
            "severity": self.severity.value,
            "message": self.message,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata,
            "acknowledged": self.acknowledged,
        }


class AlertThreshold:
    """Threshold configuration for alert triggering."""

    def __init__(
        self,
        alert_type: AlertType,
        threshold_value: float,
        window_seconds: int = 60,
        severity: AlertSeverity = AlertSeverity.WARNING,
    ):
        """Initialize alert threshold.
        
        Args:
            alert_type: Type of alert
            threshold_value: Threshold value to trigger alert
            window_seconds: Time window for evaluation
            severity: Alert severity level
        """
        self.alert_type = alert_type
        self.threshold_value = threshold_value
        self.window_seconds = window_seconds
        self.severity = severity


class AlertManager:
    """Manage alerts and thresholds."""

    def __init__(self):
        """Initialize alert manager."""
        self.alerts: List[Alert] = []
        self.thresholds: Dict[AlertType, AlertThreshold] = {}
        self.handlers: Dict[AlertType, List[Callable]] = {}
        self._setup_default_thresholds()

    def _setup_default_thresholds(self):
        """Set up default alert thresholds."""
        self.set_threshold(
            AlertType.HIGH_ERROR_RATE,
            AlertThreshold(
                alert_type=AlertType.HIGH_ERROR_RATE,
                threshold_value=0.05,  # 5% error rate
                window_seconds=60,
                severity=AlertSeverity.ERROR,
            ),
        )

        self.set_threshold(
            AlertType.HIGH_RESPONSE_TIME,
            AlertThreshold(
                alert_type=AlertType.HIGH_RESPONSE_TIME,
                threshold_value=500,  # 500ms
                window_seconds=60,
                severity=AlertSeverity.WARNING,
            ),
        )

        self.set_threshold(
            AlertType.LOW_CACHE_HIT_RATE,
            AlertThreshold(
                alert_type=AlertType.LOW_CACHE_HIT_RATE,
                threshold_value=0.5,  # 50% hit rate
                window_seconds=300,
                severity=AlertSeverity.WARNING,
            ),
        )

        self.set_threshold(
            AlertType.DATABASE_CONNECTION_FAILURE,
            AlertThreshold(
                alert_type=AlertType.DATABASE_CONNECTION_FAILURE,
                threshold_value=1,  # Any failure
                window_seconds=60,
                severity=AlertSeverity.CRITICAL,
            ),
        )

        self.set_threshold(
            AlertType.EXTERNAL_API_FAILURE,
            AlertThreshold(
                alert_type=AlertType.EXTERNAL_API_FAILURE,
                threshold_value=0.1,  # 10% failure rate
                window_seconds=300,
                severity=AlertSeverity.ERROR,
            ),
        )

        self.set_threshold(
            AlertType.THREAT_FEED_SYNC_FAILURE,
            AlertThreshold(
                alert_type=AlertType.THREAT_FEED_SYNC_FAILURE,
                threshold_value=1,  # Any failure
                window_seconds=3600,
                severity=AlertSeverity.ERROR,
            ),
        )

    def set_threshold(self, alert_type: AlertType, threshold: AlertThreshold):
        """Set alert threshold.
        
        Args:
            alert_type: Type of alert
            threshold: AlertThreshold configuration
        """
        self.thresholds[alert_type] = threshold
        logger.info(
            f"Alert threshold set: {alert_type.value}={threshold.threshold_value}",
            extra={
                "alert_type": alert_type.value,
                "threshold": threshold.threshold_value,
            },
        )

    def register_handler(
        self,
        alert_type: AlertType,
        handler: Callable[[Alert], None],
    ):
        """Register handler for alert type.
        
        Args:
            alert_type: Type of alert
            handler: Callable to handle alert
        """
        if alert_type not in self.handlers:
            self.handlers[alert_type] = []
        self.handlers[alert_type].append(handler)

    def trigger_alert(
        self,
        alert_type: AlertType,
        message: str,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        """Trigger an alert.
        
        Args:
            alert_type: Type of alert
            message: Alert message
            metadata: Optional metadata
        """
        threshold = self.thresholds.get(alert_type)
        severity = threshold.severity if threshold else AlertSeverity.WARNING

        alert = Alert(
            alert_type=alert_type,
            severity=severity,
            message=message,
            timestamp=datetime.utcnow(),
            metadata=metadata or {},
        )

        self.alerts.append(alert)

        # Log alert
        log_level = {
            AlertSeverity.INFO: logging.INFO,
            AlertSeverity.WARNING: logging.WARNING,
            AlertSeverity.ERROR: logging.ERROR,
            AlertSeverity.CRITICAL: logging.CRITICAL,
        }.get(severity, logging.WARNING)

        # Create safe extra dict without reserved keys
        alert_dict = alert.to_dict()
        safe_extra = {
            "alert_type_value": alert_dict["alert_type"],
            "alert_severity": alert_dict["severity"],
            "alert_timestamp": alert_dict["timestamp"],
            "alert_metadata": alert_dict["metadata"],
        }

        logger.log(
            log_level,
            f"Alert triggered: {alert_type.value} - {message}",
            extra=safe_extra,
        )

        # Call handlers
        if alert_type in self.handlers:
            for handler in self.handlers[alert_type]:
                try:
                    handler(alert)
                except Exception as e:
                    logger.error(
                        f"Error in alert handler: {str(e)}",
                        extra={"alert_type": alert_type.value},
                    )

    def acknowledge_alert(self, alert_index: int):
        """Acknowledge an alert.
        
        Args:
            alert_index: Index of alert to acknowledge
        """
        if 0 <= alert_index < len(self.alerts):
            self.alerts[alert_index].acknowledged = True
            logger.info(
                f"Alert acknowledged: {self.alerts[alert_index].alert_type.value}",
                extra={"alert_index": alert_index},
            )

    def get_active_alerts(self) -> List[Alert]:
        """Get active (unacknowledged) alerts.
        
        Returns:
            List of active alerts
        """
        return [a for a in self.alerts if not a.acknowledged]

    def get_alerts_by_severity(self, severity: AlertSeverity) -> List[Alert]:
        """Get alerts by severity level.
        
        Args:
            severity: Alert severity level
            
        Returns:
            List of alerts with specified severity
        """
        return [a for a in self.alerts if a.severity == severity]

    def get_alerts_summary(self) -> Dict[str, Any]:
        """Get summary of alerts.
        
        Returns:
            Dictionary with alerts summary
        """
        active = self.get_active_alerts()
        return {
            "total_alerts": len(self.alerts),
            "active_alerts": len(active),
            "critical_alerts": len(self.get_alerts_by_severity(AlertSeverity.CRITICAL)),
            "error_alerts": len(self.get_alerts_by_severity(AlertSeverity.ERROR)),
            "warning_alerts": len(self.get_alerts_by_severity(AlertSeverity.WARNING)),
            "info_alerts": len(self.get_alerts_by_severity(AlertSeverity.INFO)),
        }

    def clear_alerts(self, alert_type: Optional[AlertType] = None):
        """Clear alerts.
        
        Args:
            alert_type: Specific alert type to clear (None for all)
        """
        if alert_type:
            self.alerts = [a for a in self.alerts if a.alert_type != alert_type]
        else:
            self.alerts.clear()


# Global alert manager instance
_alert_manager: Optional[AlertManager] = None


def get_alert_manager() -> AlertManager:
    """Get global alert manager instance.
    
    Returns:
        AlertManager instance
    """
    global _alert_manager
    if _alert_manager is None:
        _alert_manager = AlertManager()
    return _alert_manager


def setup_default_alert_handlers():
    """Set up default alert handlers."""
    manager = get_alert_manager()

    def log_critical_alert(alert: Alert):
        """Log critical alerts to file."""
        if alert.severity == AlertSeverity.CRITICAL:
            logger.critical(
                f"CRITICAL ALERT: {alert.message}",
                extra=alert.to_dict(),
            )

    def log_error_alert(alert: Alert):
        """Log error alerts."""
        if alert.severity == AlertSeverity.ERROR:
            logger.error(
                f"ERROR ALERT: {alert.message}",
                extra=alert.to_dict(),
            )

    # Register handlers for all alert types
    for alert_type in AlertType:
        manager.register_handler(alert_type, log_critical_alert)
        manager.register_handler(alert_type, log_error_alert)

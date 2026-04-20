# Logging, Monitoring, and Error Handling Framework

## Overview

This document describes the comprehensive logging, monitoring, and error handling framework implemented for the Phishing Detection System. The framework provides structured JSON logging, performance monitoring, metrics collection, and alert management for critical events.

## Components

### 1. Structured JSON Logging (`app/core/logging.py`)

#### Features
- **JSON Formatter**: Converts log records to structured JSON format for easy parsing and aggregation
- **Plain Text Formatter**: Alternative formatter for human-readable console output
- **Dual Output**: Logs to both console and file simultaneously
- **Error Logging**: Separate error log file for ERROR and CRITICAL level logs
- **Custom Fields**: Support for custom fields (user_id, request_id, duration_ms, etc.)

#### Usage

```python
from app.core.logging import get_logger

logger = get_logger(__name__)

# Basic logging
logger.info("Operation started")

# Logging with extra fields
logger.info(
    "Request processed",
    extra={
        "user_id": "user123",
        "request_id": "req456",
        "duration_ms": 45.5,
        "status_code": 200,
    }
)

# Error logging with exception
try:
    risky_operation()
except Exception as e:
    logger.error("Operation failed", exc_info=True)
```

#### Configuration

Set in `.env` or `config.py`:
```
LOG_LEVEL=INFO              # DEBUG, INFO, WARNING, ERROR, CRITICAL
LOG_FORMAT=json             # json or plain
LOG_FILE=logs/app.log       # Path to log file
```

#### Log Output Example

```json
{
  "timestamp": "2024-01-15T10:30:45.123456",
  "level": "INFO",
  "logger": "app.services.detection_engine",
  "message": "URL analysis completed",
  "module": "detection_engine",
  "function": "analyze_url",
  "line": 42,
  "user_id": "user123",
  "request_id": "req456",
  "duration_ms": 45.5,
  "status_code": 200
}
```

### 2. Performance Monitoring (`app/core/monitoring.py`)

#### Features
- **Operation Tracking**: Track performance metrics for any operation
- **Async Context Manager**: Easy integration with async code
- **Automatic Timing**: Automatically measures operation duration
- **Error Handling**: Captures and logs errors during operations
- **Metrics Aggregation**: Aggregates metrics for statistical analysis
- **Response Time Middleware**: Tracks API response times

#### Usage

```python
from app.core.monitoring import get_performance_monitor

monitor = get_performance_monitor()

# Track operation performance
async with monitor.track("url_analysis", metadata={"url": "https://example.com"}) as metrics:
    # Perform operation
    result = await analyze_url("https://example.com")
    # Metrics automatically recorded on exit

# Get metrics summary
summary = monitor.get_metrics_summary("url_analysis")
print(summary)
# Output:
# {
#   "operation": "url_analysis",
#   "count": 100,
#   "success_count": 98,
#   "error_count": 2,
#   "error_rate": 0.02,
#   "min_ms": 25.5,
#   "max_ms": 150.3,
#   "avg_ms": 65.2,
#   "p50_ms": 60.0,
#   "p95_ms": 120.0,
#   "p99_ms": 145.0
# }
```

#### Response Time Middleware

Automatically added to FastAPI app to track all API response times:

```python
# Automatically logs response time for each request
# Response time available in X-Response-Time header
```

### 3. Metrics Collection (`app/core/metrics.py`)

#### Features
- **Flexible Metric Recording**: Record any metric with labels
- **Time-Series Data**: Store metrics with timestamps
- **Aggregation**: Calculate averages over time windows
- **Specialized Metrics**: Pre-built methods for common metrics

#### Usage

```python
from app.core.metrics import get_metrics_collector

collector = get_metrics_collector()

# Record API response time
collector.record_response_time("/api/analyze/url", 45.5)

# Record cache hit/miss
collector.record_cache_hit("domain_reputation", True)

# Record detection result
collector.record_detection_result("nlp_engine", "PHISHING", 0.95)

# Record error
collector.record_error("connection_error", "/api/analyze")

# Record database query
collector.record_database_query("find", 12.3)

# Record external API call
collector.record_external_api_call("gemini_api", 150.0, success=True)

# Get metrics summary
summary = collector.get_metrics_summary()
print(summary)
```

#### Metrics Types

- **api_response_time_ms**: API endpoint response times
- **cache_hit_rate**: Cache hit/miss tracking
- **detection_confidence**: Detection engine confidence scores
- **error_count**: Error occurrences by type
- **database_query_time_ms**: Database query performance
- **external_api_call_time_ms**: External API call performance

### 4. Error Handling (`app/core/error_handler.py`)

#### Features
- **Centralized Error Handling**: Middleware for catching and handling errors
- **Exception Handlers**: FastAPI exception handlers for specific error types
- **Error Logging**: Detailed error logging with stack traces
- **Graceful Degradation**: Returns meaningful error responses

#### Usage

```python
from app.core.exceptions import PhishingDetectionException

# Raise custom exception
raise PhishingDetectionException(
    message="Invalid URL format",
    error_code="INVALID_URL",
    status_code=400,
)

# Exception automatically caught and logged
# Returns JSON response:
# {
#   "detail": "Invalid URL format",
#   "error_code": "INVALID_URL"
# }
```

#### Error Response Format

```json
{
  "detail": "Error message",
  "error_code": "ERROR_CODE"
}
```

### 5. Alert Management (`app/core/alerts.py`)

#### Features
- **Alert Types**: Pre-defined alert types for common issues
- **Severity Levels**: INFO, WARNING, ERROR, CRITICAL
- **Thresholds**: Configurable thresholds for alert triggering
- **Alert Handlers**: Register custom handlers for alerts
- **Alert History**: Track all alerts with timestamps
- **Alert Acknowledgment**: Mark alerts as acknowledged

#### Alert Types

- `HIGH_ERROR_RATE`: Error rate exceeds threshold
- `HIGH_RESPONSE_TIME`: API response time exceeds threshold
- `LOW_CACHE_HIT_RATE`: Cache hit rate below threshold
- `DATABASE_CONNECTION_FAILURE`: Database connection failed
- `EXTERNAL_API_FAILURE`: External API call failed
- `THREAT_FEED_SYNC_FAILURE`: Threat intelligence feed sync failed
- `RATE_LIMIT_EXCEEDED`: Rate limit exceeded
- `AUTHENTICATION_FAILURE`: Authentication failed
- `MALICIOUS_PATTERN_DETECTED`: Malicious pattern detected

#### Usage

```python
from app.core.alerts import get_alert_manager, AlertType, AlertSeverity

manager = get_alert_manager()

# Trigger alert
manager.trigger_alert(
    AlertType.HIGH_ERROR_RATE,
    "Error rate exceeded 5%",
    metadata={"error_rate": 0.1, "threshold": 0.05}
)

# Register custom handler
def send_slack_notification(alert):
    if alert.severity == AlertSeverity.CRITICAL:
        # Send to Slack
        pass

manager.register_handler(AlertType.DATABASE_CONNECTION_FAILURE, send_slack_notification)

# Get active alerts
active = manager.get_active_alerts()

# Get alerts by severity
critical = manager.get_alerts_by_severity(AlertSeverity.CRITICAL)

# Acknowledge alert
manager.acknowledge_alert(0)

# Get alerts summary
summary = manager.get_alerts_summary()
# {
#   "total_alerts": 10,
#   "active_alerts": 3,
#   "critical_alerts": 1,
#   "error_alerts": 2,
#   "warning_alerts": 5,
#   "info_alerts": 2
# }
```

#### Default Thresholds

| Alert Type | Threshold | Window | Severity |
|-----------|-----------|--------|----------|
| HIGH_ERROR_RATE | 5% | 60s | ERROR |
| HIGH_RESPONSE_TIME | 500ms | 60s | WARNING |
| LOW_CACHE_HIT_RATE | 50% | 300s | WARNING |
| DATABASE_CONNECTION_FAILURE | Any | 60s | CRITICAL |
| EXTERNAL_API_FAILURE | 10% | 300s | ERROR |
| THREAT_FEED_SYNC_FAILURE | Any | 3600s | ERROR |

## Integration with FastAPI

### Middleware Stack

The middleware is applied in the following order (from outermost to innermost):

1. **ResponseTimeMiddleware**: Tracks response times
2. **ErrorHandlerMiddleware**: Catches and handles errors
3. **InputSanitizationMiddleware**: Sanitizes input data
4. **RequestValidationMiddleware**: Validates requests
5. **DuplicateRequestMiddleware**: Detects duplicate requests
6. **RateLimitMiddleware**: Enforces rate limits
7. **CORSMiddleware**: Handles CORS

### Setup in main.py

```python
from app.core.error_handler import setup_error_handlers
from app.core.alerts import setup_default_alert_handlers

# Setup error handlers
setup_error_handlers(app)

# Setup alert handlers
setup_default_alert_handlers()
```

## Best Practices

### 1. Logging

- Use appropriate log levels (DEBUG, INFO, WARNING, ERROR, CRITICAL)
- Include relevant context in extra fields
- Log errors with exception info for debugging
- Avoid logging sensitive information (passwords, tokens)

```python
# Good
logger.info(
    "User login successful",
    extra={"user_id": "user123", "ip": "192.168.1.1"}
)

# Bad
logger.info(f"User {username} logged in with password {password}")
```

### 2. Performance Monitoring

- Track critical operations
- Use meaningful operation names
- Include relevant metadata
- Monitor response times for SLA compliance

```python
async with monitor.track("gemini_api_call", metadata={"model": "gemini-pro"}) as metrics:
    response = await gemini_client.generate_content(prompt)
```

### 3. Metrics Collection

- Record metrics for all key operations
- Use consistent metric names
- Include relevant labels for filtering
- Monitor trends over time

```python
collector.record_response_time(request.url.path, duration_ms)
collector.record_cache_hit("domain_reputation", cache_hit)
```

### 4. Error Handling

- Use specific exception types
- Provide meaningful error messages
- Include error codes for client handling
- Log errors with full context

```python
try:
    result = await analyze_url(url)
except InvalidURLException as e:
    logger.error(f"Invalid URL: {url}", exc_info=True)
    raise PhishingDetectionException(
        message="Invalid URL format",
        error_code="INVALID_URL",
        status_code=400,
    )
```

### 5. Alert Management

- Set appropriate thresholds
- Register handlers for critical alerts
- Monitor alert trends
- Acknowledge and investigate alerts

```python
# Set custom threshold
manager.set_threshold(
    AlertType.HIGH_ERROR_RATE,
    AlertThreshold(
        alert_type=AlertType.HIGH_ERROR_RATE,
        threshold_value=0.02,  # 2% error rate
        window_seconds=60,
        severity=AlertSeverity.CRITICAL,
    )
)
```

## Monitoring Dashboard

### Key Metrics to Monitor

1. **API Performance**
   - Response time (p50, p95, p99)
   - Request rate
   - Error rate

2. **Detection Accuracy**
   - Phishing detection rate
   - False positive rate
   - Confidence scores

3. **System Health**
   - Database query times
   - Cache hit rates
   - External API latencies

4. **Alerts**
   - Active alerts count
   - Critical alerts
   - Alert resolution time

### Example Prometheus Metrics

```
# API response times
api_response_time_ms{endpoint="/api/analyze/url",quantile="0.95"} 120.5

# Cache hit rate
cache_hit_rate{cache_type="domain_reputation"} 0.85

# Detection confidence
detection_confidence{engine="nlp_engine",verdict="PHISHING"} 0.95

# Error count
error_count{error_type="connection_error"} 5
```

## Testing

Comprehensive tests are provided in `tests/test_logging_monitoring.py`:

```bash
pytest tests/test_logging_monitoring.py -v
```

Test coverage includes:
- JSON and plain text formatting
- Performance metrics tracking
- Metrics collection and aggregation
- Alert management and handlers
- Error handling middleware
- Global singleton instances

## Troubleshooting

### Issue: Logs not appearing

**Solution**: Check log level configuration and ensure handlers are properly initialized

```python
from app.core.logging import setup_logging
setup_logging(log_level="DEBUG")
```

### Issue: High memory usage from metrics

**Solution**: Clear old metrics periodically

```python
monitor = get_performance_monitor()
monitor.clear_metrics()  # Clear all metrics
```

### Issue: Alerts not triggering

**Solution**: Verify threshold configuration and alert handlers

```python
manager = get_alert_manager()
print(manager.thresholds)  # Check configured thresholds
print(manager.handlers)    # Check registered handlers
```

## Future Enhancements

1. **Log Aggregation**: Integration with ELK stack or CloudWatch
2. **Metrics Export**: Prometheus metrics endpoint
3. **Distributed Tracing**: OpenTelemetry integration
4. **Alert Routing**: PagerDuty, Slack, email integration
5. **Performance Profiling**: Detailed profiling for hot paths
6. **Custom Dashboards**: Grafana dashboard templates

## References

- [Python Logging Documentation](https://docs.python.org/3/library/logging.html)
- [Structured Logging Best Practices](https://www.kartar.net/2015/12/structured-logging/)
- [Prometheus Metrics](https://prometheus.io/docs/concepts/data_model/)
- [OpenTelemetry](https://opentelemetry.io/)

# Metrics Catalog

## Overview

This document provides a comprehensive catalog of all metrics exposed by the Phishing Detection System. Each metric includes its type, description, labels, and example queries.

## Metric Types

- **Counter**: Cumulative metric that only increases (e.g., total requests)
- **Gauge**: Metric that can go up or down (e.g., active connections)
- **Histogram**: Samples observations and counts them in buckets (e.g., request duration)

## HTTP Request Metrics

### http_requests_total

**Type**: Counter

**Description**: Total number of HTTP requests received

**Labels**:
- `method`: HTTP method (GET, POST, PUT, DELETE)
- `endpoint`: API endpoint path
- `status`: HTTP status code

**Example Queries**:
```promql
# Total requests per second
rate(http_requests_total[5m])

# Requests by endpoint
sum(rate(http_requests_total[5m])) by (endpoint)

# Error rate (5xx responses)
sum(rate(http_requests_total{status=~"5.."}[5m])) / sum(rate(http_requests_total[5m]))
```

### http_request_duration_seconds

**Type**: Histogram

**Description**: HTTP request duration in seconds

**Labels**:
- `method`: HTTP method
- `endpoint`: API endpoint path

**Buckets**: 0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 0.75, 1.0, 2.5, 5.0, 7.5, 10.0

**Example Queries**:
```promql
# 95th percentile response time
histogram_quantile(0.95, sum(rate(http_request_duration_seconds_bucket[5m])) by (le))

# Average response time by endpoint
rate(http_request_duration_seconds_sum[5m]) / rate(http_request_duration_seconds_count[5m])

# Requests exceeding 100ms
sum(rate(http_request_duration_seconds_bucket{le="0.1"}[5m]))
```

### http_requests_in_progress

**Type**: Gauge

**Description**: Number of HTTP requests currently being processed

**Labels**:
- `method`: HTTP method
- `endpoint`: API endpoint path

**Example Queries**:
```promql
# Current active requests
sum(http_requests_in_progress)

# Active requests by endpoint
sum(http_requests_in_progress) by (endpoint)
```

## Error Metrics

### phishing_api_errors_total

**Type**: Counter

**Description**: Total number of errors by type

**Labels**:
- `error_type`: Type of error (ValueError, ConnectionError, etc.)
- `endpoint`: API endpoint where error occurred

**Example Queries**:
```promql
# Error rate by type
rate(phishing_api_errors_total[5m])

# Most common errors
topk(5, sum(rate(phishing_api_errors_total[5m])) by (error_type))
```

## Cache Metrics

### cache_hits_total

**Type**: Counter

**Description**: Total number of cache hits

**Labels**:
- `cache_type`: Type of cache (domain_reputation, url_analysis, etc.)

**Example Queries**:
```promql
# Cache hit rate
sum(rate(cache_hits_total[5m])) / sum(rate(cache_requests_total[5m]))

# Hit rate by cache type
sum(rate(cache_hits_total[5m])) by (cache_type) / sum(rate(cache_requests_total[5m])) by (cache_type)
```

### cache_misses_total

**Type**: Counter

**Description**: Total number of cache misses

**Labels**:
- `cache_type`: Type of cache

**Example Queries**:
```promql
# Cache miss rate
sum(rate(cache_misses_total[5m])) / sum(rate(cache_requests_total[5m]))
```

### cache_requests_total

**Type**: Counter

**Description**: Total number of cache requests

**Labels**:
- `cache_type`: Type of cache

**Example Queries**:
```promql
# Total cache requests per second
rate(cache_requests_total[5m])
```

## External API Metrics

### external_api_call_duration_seconds

**Type**: Histogram

**Description**: External API call duration in seconds

**Labels**:
- `api_name`: Name of external API (gemini, misp, otx, whois, etc.)
- `operation`: Operation performed

**Buckets**: 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0

**Example Queries**:
```promql
# 95th percentile API call duration
histogram_quantile(0.95, sum(rate(external_api_call_duration_seconds_bucket[5m])) by (le, api_name))

# Slowest APIs
topk(5, histogram_quantile(0.95, sum(rate(external_api_call_duration_seconds_bucket[5m])) by (le, api_name)))
```

### external_api_errors_total

**Type**: Counter

**Description**: Total number of external API errors

**Labels**:
- `api_name`: Name of external API
- `error_type`: Type of error

**Example Queries**:
```promql
# API error rate
rate(external_api_errors_total[5m])

# Most problematic APIs
topk(5, sum(rate(external_api_errors_total[5m])) by (api_name))
```

## Detection Engine Metrics

### detection_requests_total

**Type**: Counter

**Description**: Total number of detection requests

**Labels**:
- `detection_type`: Type of detection (url, email, sms, visual, graph)
- `verdict`: Detection verdict (phishing, legitimate, suspicious)

**Example Queries**:
```promql
# Detection requests per second
rate(detection_requests_total[5m])

# Phishing detection rate
sum(rate(detection_requests_total{verdict="phishing"}[5m]))

# Detection distribution by type
sum(rate(detection_requests_total[5m])) by (detection_type)
```

### detection_duration_seconds

**Type**: Histogram

**Description**: Detection engine processing duration in seconds

**Labels**:
- `detection_type`: Type of detection

**Buckets**: 0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 1.0, 2.0

**Example Queries**:
```promql
# 95th percentile detection time
histogram_quantile(0.95, sum(rate(detection_duration_seconds_bucket[5m])) by (le, detection_type))

# Average detection time
rate(detection_duration_seconds_sum[5m]) / rate(detection_duration_seconds_count[5m])
```

### detection_confidence_score

**Type**: Histogram

**Description**: Detection confidence scores (0-1)

**Labels**:
- `detection_type`: Type of detection
- `verdict`: Detection verdict

**Buckets**: 0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0

**Example Queries**:
```promql
# Average confidence score
rate(detection_confidence_score_sum[5m]) / rate(detection_confidence_score_count[5m])

# Low confidence detections (< 0.7)
sum(rate(detection_confidence_score_bucket{le="0.7"}[5m]))
```

### phishing_detected_total

**Type**: Counter

**Description**: Total number of phishing attempts detected

**Labels**:
- `source`: Source of phishing (url, email, sms)
- `detection_method`: Method that detected it (nlp, url_analysis, visual, graph)

**Example Queries**:
```promql
# Phishing detections per second
rate(phishing_detected_total[5m])

# Detections by source
sum(rate(phishing_detected_total[5m])) by (source)

# Most effective detection method
topk(3, sum(rate(phishing_detected_total[5m])) by (detection_method))
```

## Database Metrics

### db_query_duration_seconds

**Type**: Histogram

**Description**: Database query duration in seconds

**Labels**:
- `operation`: Database operation (find, insert, update, delete)
- `collection`: Collection name

**Buckets**: 0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0

**Example Queries**:
```promql
# 95th percentile query time
histogram_quantile(0.95, sum(rate(db_query_duration_seconds_bucket[5m])) by (le, operation))

# Slow queries (> 100ms)
sum(rate(db_query_duration_seconds_bucket{le="0.1"}[5m]))
```

### db_errors_total

**Type**: Counter

**Description**: Total number of database errors

**Labels**:
- `operation`: Database operation
- `error_type`: Type of error

**Example Queries**:
```promql
# Database error rate
rate(db_errors_total[5m])

# Connection errors
sum(rate(db_errors_total{error_type="ConnectionError"}[5m]))
```

## Business Metrics

### false_positives_total

**Type**: Counter

**Description**: Total number of false positives reported by users

**Labels**:
- `detection_type`: Type of detection that was false positive

**Example Queries**:
```promql
# False positive rate
rate(false_positives_total[5m])

# False positives by detection type
sum(rate(false_positives_total[5m])) by (detection_type)
```

### user_feedback_total

**Type**: Counter

**Description**: Total number of user feedback submissions

**Labels**:
- `feedback_type`: Type of feedback (false_positive, false_negative, correct)

**Example Queries**:
```promql
# Feedback submissions per second
rate(user_feedback_total[5m])

# Feedback distribution
sum(rate(user_feedback_total[5m])) by (feedback_type)
```

## System Health Metrics

### component_health_status

**Type**: Gauge

**Description**: Component health status (1=healthy, 0=unhealthy)

**Labels**:
- `component`: Component name (database, redis, gemini_api, etc.)

**Example Queries**:
```promql
# Unhealthy components
component_health_status == 0

# Component health overview
component_health_status
```

## Recording Rules

For frequently used queries, consider creating recording rules in Prometheus:

```yaml
groups:
  - name: phishing_detection_rules
    interval: 30s
    rules:
      # Pre-calculate error rate
      - record: job:http_error_rate:rate5m
        expr: sum(rate(http_requests_total{status=~"5.."}[5m])) / sum(rate(http_requests_total[5m]))
      
      # Pre-calculate cache hit rate
      - record: job:cache_hit_rate:rate5m
        expr: sum(rate(cache_hits_total[5m])) / sum(rate(cache_requests_total[5m]))
      
      # Pre-calculate p95 response time
      - record: job:http_request_duration:p95
        expr: histogram_quantile(0.95, sum(rate(http_request_duration_seconds_bucket[5m])) by (le))
```

## Metric Retention

- **Prometheus**: 30 days (configurable)
- **Grafana**: Depends on Prometheus retention
- **Long-term storage**: Consider using Thanos or Cortex for longer retention

## Best Practices

1. **Label Cardinality**: Keep label cardinality low to avoid performance issues
2. **Metric Naming**: Follow Prometheus naming conventions
3. **Units**: Include units in metric names (e.g., `_seconds`, `_bytes`)
4. **Aggregation**: Use appropriate aggregation functions (sum, avg, rate)
5. **Time Windows**: Use appropriate time windows for rate calculations (typically 5m)

## Troubleshooting

### High Cardinality

If you see high memory usage in Prometheus:

```promql
# Check metric cardinality
count({__name__=~".+"}) by (__name__)

# Check label cardinality
count({__name__="http_requests_total"}) by (endpoint)
```

### Missing Metrics

If metrics are not appearing:

1. Check if FastAPI app is exposing metrics:
   ```bash
   curl http://localhost:8000/metrics
   ```

2. Check Prometheus scrape targets:
   - Visit: http://localhost:9090/targets

3. Check for scrape errors in Prometheus logs

### Incorrect Values

If metric values seem incorrect:

1. Verify metric type (Counter vs Gauge vs Histogram)
2. Check if using correct aggregation function
3. Verify time range and rate calculation window
4. Check for label mismatches

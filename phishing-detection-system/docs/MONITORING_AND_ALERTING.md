# Monitoring and Alerting Guide

## Overview

The Phishing Detection System uses Prometheus for metrics collection, Grafana for visualization, and AlertManager for alerting. This comprehensive monitoring stack provides real-time insights into system performance, detection accuracy, and infrastructure health.

## Architecture

```
┌─────────────────┐
│  FastAPI App    │
│  (Prometheus    │
│   Metrics)      │
└────────┬────────┘
         │
         │ /metrics
         │
┌────────▼────────┐      ┌──────────────┐
│   Prometheus    │─────▶│ AlertManager │
│   (Scraping &   │      │  (Alerting)  │
│    Storage)     │      └──────┬───────┘
└────────┬────────┘             │
         │                      │
         │                      ▼
         │              ┌───────────────┐
         │              │ Slack/PagerDuty│
         │              │   (Notifications)│
         │              └───────────────┘
         │
┌────────▼────────┐
│    Grafana      │
│ (Visualization) │
└─────────────────┘
```

## Components

### 1. Prometheus

**Purpose**: Metrics collection and storage

**Features**:
- Scrapes metrics from FastAPI `/metrics` endpoint every 10 seconds
- Stores time-series data for 30 days
- Evaluates alert rules every 30 seconds
- Provides PromQL query interface

**Configuration**: `k8s/monitoring/prometheus-deployment.yaml`

**Access**:
```bash
kubectl port-forward -n phishing-detection svc/prometheus 9090:9090
# Visit: http://localhost:9090
```

### 2. Grafana

**Purpose**: Metrics visualization and dashboards

**Features**:
- Pre-configured Prometheus data source
- 5 pre-built dashboards
- Auto-refresh every 30 seconds
- User authentication

**Configuration**: `k8s/monitoring/grafana-deployment.yaml`

**Default Credentials**:
- Username: `admin`
- Password: `phishing-detection-grafana-2024`

**Access**:
```bash
kubectl port-forward -n phishing-detection svc/grafana 3000:3000
# Visit: http://localhost:3000
```

### 3. AlertManager

**Purpose**: Alert routing and notification

**Features**:
- Routes alerts to Slack, PagerDuty, or email
- Groups related alerts
- Suppresses duplicate alerts
- Provides alert silencing

**Configuration**: `k8s/monitoring/alertmanager-deployment.yaml`

**Access**:
```bash
kubectl port-forward -n phishing-detection svc/alertmanager 9093:9093
# Visit: http://localhost:9093
```

## Metrics Catalog

### HTTP Request Metrics

| Metric | Type | Description | Labels |
|--------|------|-------------|--------|
| `http_requests_total` | Counter | Total HTTP requests | method, endpoint, status |
| `http_request_duration_seconds` | Histogram | Request duration | method, endpoint |
| `http_requests_in_progress` | Gauge | Active requests | method, endpoint |

### Cache Metrics

| Metric | Type | Description | Labels |
|--------|------|-------------|--------|
| `cache_hits_total` | Counter | Cache hits | cache_type |
| `cache_misses_total` | Counter | Cache misses | cache_type |
| `cache_requests_total` | Counter | Total cache requests | cache_type |

### Detection Engine Metrics

| Metric | Type | Description | Labels |
|--------|------|-------------|--------|
| `detection_requests_total` | Counter | Detection requests | detection_type, verdict |
| `detection_duration_seconds` | Histogram | Detection duration | detection_type |
| `detection_confidence_score` | Histogram | Confidence scores | detection_type, verdict |
| `phishing_detected_total` | Counter | Phishing detections | source, detection_method |

### External API Metrics

| Metric | Type | Description | Labels |
|--------|------|-------------|--------|
| `external_api_call_duration_seconds` | Histogram | API call duration | api_name, operation |
| `external_api_errors_total` | Counter | API errors | api_name, error_type |

### Database Metrics

| Metric | Type | Description | Labels |
|--------|------|-------------|--------|
| `db_query_duration_seconds` | Histogram | Query duration | operation, collection |
| `db_errors_total` | Counter | Database errors | operation, error_type |

### Business Metrics

| Metric | Type | Description | Labels |
|--------|------|-------------|--------|
| `false_positives_total` | Counter | False positives | detection_type |
| `user_feedback_total` | Counter | User feedback | feedback_type |

### System Health Metrics

| Metric | Type | Description | Labels |
|--------|------|-------------|--------|
| `component_health_status` | Gauge | Component health (1=healthy, 0=unhealthy) | component |

## Grafana Dashboards

### 1. System Overview

**Purpose**: High-level system health and performance

**Panels**:
- Request rate by method
- Response time (p95)
- Error rate
- Cache hit rate
- Active requests
- Total requests (5m window)
- Phishing detected (5m window)
- Component health status

**Use Case**: Quick system health check, identifying anomalies

### 2. API Performance

**Purpose**: Detailed API performance analysis

**Panels**:
- Response time percentiles (p50, p95, p99)
- Requests by endpoint
- Response time by endpoint
- Status code distribution
- Error rate by endpoint

**Use Case**: Performance optimization, SLA monitoring

### 3. Detection Engine

**Purpose**: Detection engine performance and accuracy

**Panels**:
- Detection requests by type
- Detection duration by type
- Phishing detected by source
- Detection confidence distribution
- Verdict distribution (pie chart)
- False positives

**Use Case**: Model performance monitoring, accuracy tracking

### 4. Infrastructure

**Purpose**: Kubernetes infrastructure monitoring

**Panels**:
- CPU usage by pod
- Memory usage by pod
- Pod count
- Pod restarts
- Network I/O
- Disk I/O

**Use Case**: Resource planning, capacity management

### 5. Error Tracking

**Purpose**: Error analysis and debugging

**Panels**:
- Error rate by type
- Errors by endpoint
- External API errors
- Database errors
- 5xx errors by status code

**Use Case**: Troubleshooting, error pattern identification

## Alert Rules

### Critical Alerts

| Alert | Condition | Duration | Action |
|-------|-----------|----------|--------|
| `CriticalAPIResponseTime` | p95 > 1.0s | 2m | PagerDuty + Slack |
| `HighErrorRate` | Error rate > 1% | 5m | PagerDuty + Slack |
| `PhishingAPIDown` | API unreachable | 2m | PagerDuty + Slack |
| `MongoDBDown` | MongoDB unreachable | 2m | PagerDuty + Slack |
| `RedisDown` | Redis unreachable | 2m | PagerDuty + Slack |
| `DatabaseConnectionFailures` | Connection errors | 2m | PagerDuty + Slack |

### Warning Alerts

| Alert | Condition | Duration | Action |
|-------|-----------|----------|--------|
| `HighAPIResponseTime` | p95 > 0.5s | 5m | Slack |
| `LowCacheHitRate` | Hit rate < 50% | 10m | Slack |
| `ExternalAPIFailures` | API errors > 0.1/s | 5m | Slack |
| `HighMemoryUsage` | Memory > 90% | 5m | Slack |
| `HighCPUUsage` | CPU > 90% | 5m | Slack |

## Configuration

### 1. Configure AlertManager

Edit `k8s/monitoring/alertmanager-deployment.yaml`:

```yaml
# Slack webhook
slack_api_url: 'https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK'

# PagerDuty integration key
service_key: 'YOUR_PAGERDUTY_INTEGRATION_KEY'
```

Apply changes:
```bash
kubectl apply -f k8s/monitoring/alertmanager-deployment.yaml
kubectl rollout restart deployment/alertmanager -n phishing-detection
```

### 2. Configure Prometheus Scrape Targets

Edit `k8s/monitoring/prometheus-deployment.yaml`:

```yaml
scrape_configs:
  - job_name: 'phishing-api'
    static_configs:
      - targets: ['phishing-api:8000']
```

Apply changes:
```bash
kubectl apply -f k8s/monitoring/prometheus-deployment.yaml
kubectl rollout restart deployment/prometheus -n phishing-detection
```

### 3. Update Grafana Credentials

Edit `k8s/monitoring/grafana-deployment.yaml`:

```yaml
stringData:
  admin-user: your-username
  admin-password: your-secure-password
```

Apply changes:
```bash
kubectl apply -f k8s/monitoring/grafana-deployment.yaml
kubectl rollout restart deployment/grafana -n phishing-detection
```

## Deployment

### Quick Start

```bash
# Deploy entire monitoring stack
cd phishing-detection-system/k8s/monitoring
./deploy-monitoring.sh
```

### Manual Deployment

```bash
# Deploy Prometheus
kubectl apply -f k8s/monitoring/prometheus-deployment.yaml

# Deploy AlertManager
kubectl apply -f k8s/monitoring/alertmanager-deployment.yaml

# Deploy Grafana
kubectl apply -f k8s/monitoring/grafana-dashboards.yaml
kubectl apply -f k8s/monitoring/grafana-deployment.yaml

# Deploy Exporters
kubectl apply -f k8s/monitoring/exporters.yaml
```

### Verify Deployment

```bash
# Check pod status
kubectl get pods -n phishing-detection | grep -E "prometheus|grafana|alertmanager|exporter"

# Check services
kubectl get svc -n phishing-detection | grep -E "prometheus|grafana|alertmanager|exporter"

# Check PVCs
kubectl get pvc -n phishing-detection | grep -E "prometheus|grafana|alertmanager"
```

## Accessing Services

### Local Access (Port Forwarding)

```bash
# Prometheus
kubectl port-forward -n phishing-detection svc/prometheus 9090:9090

# Grafana
kubectl port-forward -n phishing-detection svc/grafana 3000:3000

# AlertManager
kubectl port-forward -n phishing-detection svc/alertmanager 9093:9093
```

### External Access (Ingress)

Create an Ingress resource:

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: monitoring-ingress
  namespace: phishing-detection
spec:
  rules:
    - host: prometheus.example.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: prometheus
                port:
                  number: 9090
    - host: grafana.example.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: grafana
                port:
                  number: 3000
    - host: alertmanager.example.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: alertmanager
                port:
                  number: 9093
```

## Troubleshooting

### Prometheus Not Scraping Metrics

**Symptoms**: No data in Grafana, empty Prometheus targets

**Solutions**:
1. Check if FastAPI app is exposing `/metrics` endpoint:
   ```bash
   kubectl port-forward -n phishing-detection svc/phishing-api 8000:8000
   curl http://localhost:8000/metrics
   ```

2. Check Prometheus targets:
   ```bash
   kubectl port-forward -n phishing-detection svc/prometheus 9090:9090
   # Visit: http://localhost:9090/targets
   ```

3. Check Prometheus logs:
   ```bash
   kubectl logs -n phishing-detection deployment/prometheus
   ```

### Grafana Dashboards Not Loading

**Symptoms**: Empty dashboards, "No data" messages

**Solutions**:
1. Verify Prometheus data source:
   - Go to Configuration > Data Sources
   - Test Prometheus connection

2. Check dashboard queries:
   - Edit panel
   - Verify PromQL query syntax

3. Check time range:
   - Ensure time range includes data

### Alerts Not Firing

**Symptoms**: No alerts in AlertManager, no notifications

**Solutions**:
1. Check alert rules in Prometheus:
   ```bash
   kubectl port-forward -n phishing-detection svc/prometheus 9090:9090
   # Visit: http://localhost:9090/alerts
   ```

2. Check AlertManager configuration:
   ```bash
   kubectl logs -n phishing-detection deployment/alertmanager
   ```

3. Verify notification channels:
   - Test Slack webhook manually
   - Verify PagerDuty integration key

### High Memory Usage

**Symptoms**: Prometheus OOMKilled, slow queries

**Solutions**:
1. Reduce retention time:
   ```yaml
   args:
     - '--storage.tsdb.retention.time=15d'  # Reduce from 30d
   ```

2. Increase memory limits:
   ```yaml
   resources:
     limits:
       memory: 8Gi  # Increase from 4Gi
   ```

3. Reduce scrape frequency:
   ```yaml
   scrape_interval: 30s  # Increase from 15s
   ```

## Best Practices

### 1. Metric Naming

- Use consistent naming conventions
- Include units in metric names (e.g., `_seconds`, `_bytes`)
- Use labels for dimensions, not metric names

### 2. Alert Design

- Set appropriate thresholds based on SLAs
- Use `for` duration to avoid flapping
- Include actionable information in annotations
- Test alerts before deploying

### 3. Dashboard Design

- Group related metrics together
- Use appropriate visualization types
- Set meaningful time ranges
- Add descriptions to panels

### 4. Performance

- Use recording rules for expensive queries
- Limit cardinality of labels
- Use appropriate scrape intervals
- Monitor Prometheus resource usage

### 5. Security

- Enable authentication for Grafana
- Use RBAC for Prometheus
- Secure AlertManager webhook URLs
- Use TLS for external access

## Maintenance

### Backup

```bash
# Backup Prometheus data
kubectl exec -n phishing-detection deployment/prometheus -- tar czf /tmp/prometheus-backup.tar.gz /prometheus
kubectl cp phishing-detection/prometheus-pod:/tmp/prometheus-backup.tar.gz ./prometheus-backup.tar.gz

# Backup Grafana dashboards
kubectl exec -n phishing-detection deployment/grafana -- tar czf /tmp/grafana-backup.tar.gz /var/lib/grafana
kubectl cp phishing-detection/grafana-pod:/tmp/grafana-backup.tar.gz ./grafana-backup.tar.gz
```

### Upgrade

```bash
# Update image versions in deployment files
# Then apply changes
kubectl apply -f k8s/monitoring/prometheus-deployment.yaml
kubectl apply -f k8s/monitoring/grafana-deployment.yaml
kubectl apply -f k8s/monitoring/alertmanager-deployment.yaml

# Monitor rollout
kubectl rollout status deployment/prometheus -n phishing-detection
kubectl rollout status deployment/grafana -n phishing-detection
kubectl rollout status deployment/alertmanager -n phishing-detection
```

### Cleanup

```bash
# Delete monitoring stack
kubectl delete -f k8s/monitoring/prometheus-deployment.yaml
kubectl delete -f k8s/monitoring/grafana-deployment.yaml
kubectl delete -f k8s/monitoring/alertmanager-deployment.yaml
kubectl delete -f k8s/monitoring/exporters.yaml

# Delete PVCs (optional - will delete all data)
kubectl delete pvc prometheus-storage grafana-storage alertmanager-storage -n phishing-detection
```

## References

- [Prometheus Documentation](https://prometheus.io/docs/)
- [Grafana Documentation](https://grafana.com/docs/)
- [AlertManager Documentation](https://prometheus.io/docs/alerting/latest/alertmanager/)
- [PromQL Cheat Sheet](https://promlabs.com/promql-cheat-sheet/)

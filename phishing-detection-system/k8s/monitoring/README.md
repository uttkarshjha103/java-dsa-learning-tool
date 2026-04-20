# Monitoring Stack for Phishing Detection System

## Overview

This directory contains Kubernetes manifests for deploying a complete monitoring and alerting stack using Prometheus, Grafana, and AlertManager.

## Components

### 1. Prometheus
- **Purpose**: Metrics collection and storage
- **Port**: 9090
- **Storage**: 50Gi persistent volume
- **Retention**: 30 days
- **Scrape Interval**: 10 seconds (API), 15 seconds (others)

### 2. Grafana
- **Purpose**: Metrics visualization
- **Port**: 3000
- **Storage**: 10Gi persistent volume
- **Dashboards**: 5 pre-configured dashboards
- **Default Credentials**: admin / phishing-detection-grafana-2024

### 3. AlertManager
- **Purpose**: Alert routing and notifications
- **Port**: 9093
- **Storage**: 5Gi persistent volume
- **Channels**: Slack, PagerDuty, Email

### 4. Exporters
- **MongoDB Exporter**: Port 9216
- **Redis Exporter**: Port 9121

## Quick Start

### Deploy Everything

```bash
cd phishing-detection-system/k8s/monitoring
./deploy-monitoring.sh
```

### Deploy Individual Components

```bash
# Prometheus
kubectl apply -f prometheus-deployment.yaml

# AlertManager
kubectl apply -f alertmanager-deployment.yaml

# Grafana
kubectl apply -f grafana-dashboards.yaml
kubectl apply -f grafana-deployment.yaml

# Exporters
kubectl apply -f exporters.yaml
```

## Configuration

### 1. Configure AlertManager Notifications

Edit `alertmanager-deployment.yaml`:

```yaml
# Slack webhook
slack_api_url: 'https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK'

# PagerDuty integration key
service_key: 'YOUR_PAGERDUTY_INTEGRATION_KEY'
```

Apply changes:
```bash
kubectl apply -f alertmanager-deployment.yaml
kubectl rollout restart deployment/alertmanager -n phishing-detection
```

### 2. Update Grafana Password

Edit `grafana-deployment.yaml`:

```yaml
stringData:
  admin-user: your-username
  admin-password: your-secure-password
```

Apply changes:
```bash
kubectl apply -f grafana-deployment.yaml
kubectl rollout restart deployment/grafana -n phishing-detection
```

### 3. Customize Alert Rules

Edit `prometheus-deployment.yaml` under `alert_rules.yml`:

```yaml
- alert: YourCustomAlert
  expr: your_promql_query
  for: 5m
  labels:
    severity: warning
  annotations:
    summary: "Alert summary"
    description: "Alert description"
```

Apply changes:
```bash
kubectl apply -f prometheus-deployment.yaml
# Reload Prometheus configuration
kubectl exec -n phishing-detection deployment/prometheus -- kill -HUP 1
```

## Accessing Services

### Local Access (Port Forwarding)

```bash
# Prometheus
kubectl port-forward -n phishing-detection svc/prometheus 9090:9090
# Visit: http://localhost:9090

# Grafana
kubectl port-forward -n phishing-detection svc/grafana 3000:3000
# Visit: http://localhost:3000

# AlertManager
kubectl port-forward -n phishing-detection svc/alertmanager 9093:9093
# Visit: http://localhost:9093
```

### External Access (Ingress)

Create an Ingress resource (example in `ingress-example.yaml`):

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
```

## Grafana Dashboards

### 1. System Overview
- Request rate
- Response time (p95)
- Error rate
- Cache hit rate
- Active requests
- Phishing detected
- Component health

### 2. API Performance
- Response time percentiles (p50, p95, p99)
- Requests by endpoint
- Response time by endpoint
- Status code distribution
- Error rate by endpoint

### 3. Detection Engine
- Detection requests by type
- Detection duration
- Phishing detected by source
- Confidence distribution
- Verdict distribution
- False positives

### 4. Infrastructure
- CPU usage
- Memory usage
- Pod count
- Pod restarts
- Network I/O
- Disk I/O

### 5. Error Tracking
- Error rate by type
- Errors by endpoint
- External API errors
- Database errors
- 5xx errors

## Alert Rules

### Critical Alerts
- **CriticalAPIResponseTime**: p95 > 1.0s for 2m
- **HighErrorRate**: Error rate > 1% for 5m
- **PhishingAPIDown**: API unreachable for 2m
- **MongoDBDown**: MongoDB unreachable for 2m
- **RedisDown**: Redis unreachable for 2m
- **DatabaseConnectionFailures**: Connection errors for 2m
- **HighMemoryUsage**: Memory > 90% for 5m
- **HighCPUUsage**: CPU > 90% for 5m

### Warning Alerts
- **HighAPIResponseTime**: p95 > 0.5s for 5m
- **LowCacheHitRate**: Hit rate < 50% for 10m
- **ExternalAPIFailures**: API errors > 0.1/s for 5m

## Verification

### Check Deployment Status

```bash
# Check all monitoring pods
kubectl get pods -n phishing-detection | grep -E "prometheus|grafana|alertmanager|exporter"

# Check services
kubectl get svc -n phishing-detection | grep -E "prometheus|grafana|alertmanager|exporter"

# Check PVCs
kubectl get pvc -n phishing-detection | grep -E "prometheus|grafana|alertmanager"
```

### Verify Prometheus Targets

```bash
kubectl port-forward -n phishing-detection svc/prometheus 9090:9090
# Visit: http://localhost:9090/targets
# All targets should be "UP"
```

### Verify Grafana Dashboards

```bash
kubectl port-forward -n phishing-detection svc/grafana 3000:3000
# Visit: http://localhost:3000
# Login with admin credentials
# Check that all 5 dashboards are available
```

### Verify AlertManager

```bash
kubectl port-forward -n phishing-detection svc/alertmanager 9093:9093
# Visit: http://localhost:9093
# Check that configuration is loaded
```

## Troubleshooting

### Prometheus Not Scraping

**Problem**: No data in Grafana

**Solution**:
1. Check Prometheus targets: http://localhost:9090/targets
2. Verify API is exposing /metrics endpoint
3. Check Prometheus logs:
   ```bash
   kubectl logs -n phishing-detection deployment/prometheus
   ```

### Grafana Dashboards Empty

**Problem**: Dashboards show "No data"

**Solution**:
1. Verify Prometheus data source in Grafana
2. Check time range (ensure it includes data)
3. Verify metrics are being collected in Prometheus

### Alerts Not Firing

**Problem**: No alerts in AlertManager

**Solution**:
1. Check alert rules in Prometheus: http://localhost:9090/alerts
2. Verify AlertManager configuration
3. Check AlertManager logs:
   ```bash
   kubectl logs -n phishing-detection deployment/alertmanager
   ```

### High Memory Usage

**Problem**: Prometheus using too much memory

**Solution**:
1. Reduce retention time:
   ```yaml
   args:
     - '--storage.tsdb.retention.time=15d'
   ```
2. Increase memory limits:
   ```yaml
   resources:
     limits:
       memory: 8Gi
   ```

## Maintenance

### Backup

```bash
# Backup Prometheus data
kubectl exec -n phishing-detection deployment/prometheus -- tar czf /tmp/prometheus-backup.tar.gz /prometheus
kubectl cp phishing-detection/prometheus-pod:/tmp/prometheus-backup.tar.gz ./prometheus-backup.tar.gz

# Backup Grafana
kubectl exec -n phishing-detection deployment/grafana -- tar czf /tmp/grafana-backup.tar.gz /var/lib/grafana
kubectl cp phishing-detection/grafana-pod:/tmp/grafana-backup.tar.gz ./grafana-backup.tar.gz
```

### Upgrade

```bash
# Update image versions in deployment files
# Apply changes
kubectl apply -f prometheus-deployment.yaml
kubectl apply -f grafana-deployment.yaml
kubectl apply -f alertmanager-deployment.yaml

# Monitor rollout
kubectl rollout status deployment/prometheus -n phishing-detection
kubectl rollout status deployment/grafana -n phishing-detection
kubectl rollout status deployment/alertmanager -n phishing-detection
```

### Cleanup

```bash
# Delete monitoring stack
kubectl delete -f prometheus-deployment.yaml
kubectl delete -f grafana-deployment.yaml
kubectl delete -f alertmanager-deployment.yaml
kubectl delete -f exporters.yaml

# Delete PVCs (optional - will delete all data)
kubectl delete pvc prometheus-storage grafana-storage alertmanager-storage -n phishing-detection
```

## Files

- `prometheus-deployment.yaml`: Prometheus deployment, service, and configuration
- `grafana-deployment.yaml`: Grafana deployment, service, and configuration
- `grafana-dashboards.yaml`: Pre-configured Grafana dashboards
- `alertmanager-deployment.yaml`: AlertManager deployment, service, and configuration
- `exporters.yaml`: MongoDB and Redis exporters
- `deploy-monitoring.sh`: Automated deployment script
- `README.md`: This file

## Documentation

- [Monitoring and Alerting Guide](../../docs/MONITORING_AND_ALERTING.md)
- [Metrics Catalog](../../docs/METRICS_CATALOG.md)
- [Alert Runbook](../../docs/ALERT_RUNBOOK.md)

## Support

For issues or questions:
- Check the troubleshooting section above
- Review the documentation
- Check Prometheus/Grafana/AlertManager logs
- Contact the platform team

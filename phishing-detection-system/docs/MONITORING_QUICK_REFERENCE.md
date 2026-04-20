# Monitoring & Alerting Quick Reference

## Quick Deploy

```bash
cd phishing-detection-system/k8s/monitoring
./deploy-monitoring.sh
```

## Quick Access

```bash
# Prometheus
kubectl port-forward -n phishing-detection svc/prometheus 9090:9090

# Grafana (admin / phishing-detection-grafana-2024)
kubectl port-forward -n phishing-detection svc/grafana 3000:3000

# AlertManager
kubectl port-forward -n phishing-detection svc/alertmanager 9093:9093

# Metrics endpoint
kubectl port-forward -n phishing-detection svc/phishing-api 8000:8000
curl http://localhost:8000/metrics
```

## Key Metrics

```promql
# Response time (p95)
histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))

# Error rate
sum(rate(http_requests_total{status=~"5.."}[5m])) / sum(rate(http_requests_total[5m]))

# Cache hit rate
sum(rate(cache_hits_total[5m])) / sum(rate(cache_requests_total[5m]))

# Phishing detections
rate(phishing_detected_total[5m])

# Active requests
sum(http_requests_in_progress)
```

## Critical Alerts

| Alert | Threshold | Duration |
|-------|-----------|----------|
| CriticalAPIResponseTime | p95 > 1.0s | 2m |
| HighErrorRate | >1% | 5m |
| PhishingAPIDown | Unreachable | 2m |
| MongoDBDown | Unreachable | 2m |
| RedisDown | Unreachable | 2m |

## Quick Troubleshooting

```bash
# Check pod status
kubectl get pods -n phishing-detection | grep -E "prometheus|grafana|alertmanager"

# Check logs
kubectl logs -n phishing-detection deployment/prometheus
kubectl logs -n phishing-detection deployment/grafana
kubectl logs -n phishing-detection deployment/alertmanager

# Restart services
kubectl rollout restart deployment/prometheus -n phishing-detection
kubectl rollout restart deployment/grafana -n phishing-detection
kubectl rollout restart deployment/alertmanager -n phishing-detection
```

## Configuration Files

- **Prometheus**: `k8s/monitoring/prometheus-deployment.yaml`
- **Grafana**: `k8s/monitoring/grafana-deployment.yaml`
- **AlertManager**: `k8s/monitoring/alertmanager-deployment.yaml`
- **Dashboards**: `k8s/monitoring/grafana-dashboards.yaml`
- **Exporters**: `k8s/monitoring/exporters.yaml`

## Grafana Dashboards

1. **System Overview** - High-level health and performance
2. **API Performance** - Detailed API metrics
3. **Detection Engine** - Detection performance and accuracy
4. **Infrastructure** - Kubernetes resources
5. **Error Tracking** - Error analysis

## Common Tasks

### Update Alert Rules

```bash
# Edit prometheus-deployment.yaml
vim k8s/monitoring/prometheus-deployment.yaml

# Apply changes
kubectl apply -f k8s/monitoring/prometheus-deployment.yaml

# Reload Prometheus
kubectl exec -n phishing-detection deployment/prometheus -- kill -HUP 1
```

### Update Grafana Password

```bash
# Edit grafana-deployment.yaml
vim k8s/monitoring/grafana-deployment.yaml

# Apply changes
kubectl apply -f k8s/monitoring/grafana-deployment.yaml
kubectl rollout restart deployment/grafana -n phishing-detection
```

### Configure Slack Alerts

```bash
# Edit alertmanager-deployment.yaml
vim k8s/monitoring/alertmanager-deployment.yaml

# Update slack_api_url
# Apply changes
kubectl apply -f k8s/monitoring/alertmanager-deployment.yaml
kubectl rollout restart deployment/alertmanager -n phishing-detection
```

## Documentation

- [Full Guide](MONITORING_AND_ALERTING.md)
- [Metrics Catalog](METRICS_CATALOG.md)
- [Alert Runbook](ALERT_RUNBOOK.md)
- [Monitoring README](../k8s/monitoring/README.md)

# Centralized Logging - Quick Reference

## Quick Start

```bash
# Deploy ELK stack
cd phishing-detection-system/k8s
./deploy-elk-stack.sh

# Access Kibana
kubectl port-forward -n phishing-detection svc/kibana 5601:5601
# Open http://localhost:5601

# Access Elasticsearch
kubectl port-forward -n phishing-detection svc/elasticsearch 9200:9200
```

## Common Commands

### Check Status

```bash
# All ELK components
kubectl get pods -n phishing-detection -l 'app in (elasticsearch,logstash,kibana,filebeat)'

# Elasticsearch cluster health
kubectl exec -n phishing-detection elasticsearch-0 -- curl -s http://localhost:9200/_cluster/health?pretty

# Logstash pipeline stats
kubectl exec -n phishing-detection <logstash-pod> -- curl -s http://localhost:9600/_node/stats/pipelines?pretty
```

### View Logs

```bash
# Application logs
kubectl logs -n phishing-detection -l app=phishing-detection-api --tail=100 -f

# Elasticsearch logs
kubectl logs -n phishing-detection elasticsearch-0 --tail=50

# Logstash logs
kubectl logs -n phishing-detection -l app=logstash --tail=50

# Filebeat logs
kubectl logs -n phishing-detection -l app=filebeat --tail=50
```

### Query Logs

```bash
# Search recent errors
curl -X GET "http://localhost:9200/phishing-detection-errors-*/_search?pretty" \
  -H 'Content-Type: application/json' \
  -d '{"query": {"range": {"@timestamp": {"gte": "now-1h"}}}, "size": 10}'

# Search by request ID
curl -X GET "http://localhost:9200/phishing-detection-*/_search?pretty" \
  -H 'Content-Type: application/json' \
  -d '{"query": {"term": {"log.request_id": "req-abc123"}}}'

# Search slow requests
curl -X GET "http://localhost:9200/phishing-detection-api-*/_search?pretty" \
  -H 'Content-Type: application/json' \
  -d '{"query": {"range": {"log.duration_ms": {"gte": 100}}}}'
```

## Kibana Queries (KQL)

```
# Errors in last hour
log.level: ERROR AND @timestamp >= now-1h

# Slow API requests
log.duration_ms > 100 AND log_category: api_request

# Specific user activity
log.user_id: "user-123"

# Failed external API calls
log_category: external_api AND log.level: ERROR

# Authentication failures
log.logger: *auth* AND log.level: WARNING

# Requests by endpoint
log.path: "/api/v1/analyze/url"

# High response times (P95)
log.duration_ms > 200
```

## Log Levels

| Level | Usage | Example |
|-------|-------|---------|
| DEBUG | Detailed diagnostic info | Variable values, function calls |
| INFO | General informational | Request received, operation completed |
| WARNING | Potentially harmful situations | Deprecated API usage, high latency |
| ERROR | Error events | Failed API calls, validation errors |
| CRITICAL | Critical failures | Database connection lost, service down |

## Log Categories

| Category | Description | Index Pattern |
|----------|-------------|---------------|
| api_request | API requests/responses | phishing-detection-api-* |
| error | Errors and exceptions | phishing-detection-errors-* |
| detection_engine | Detection operations | phishing-detection-detection-* |
| external_api | External API calls | phishing-detection-external-* |

## Index Patterns

```
phishing-detection-*              # All logs
phishing-detection-api-*          # API logs only
phishing-detection-errors-*       # Errors only
phishing-detection-detection-*    # Detection engine logs
phishing-detection-external-*     # External API logs
```

## Useful Kibana Visualizations

### Response Time Histogram
```
Index: phishing-detection-api-*
Metric: Average of log.duration_ms
Bucket: Histogram on log.duration_ms (interval: 10)
```

### Error Rate Over Time
```
Index: phishing-detection-errors-*
Metric: Count
Bucket: Date Histogram on @timestamp (interval: 5m)
```

### Top Endpoints by Request Count
```
Index: phishing-detection-api-*
Metric: Count
Bucket: Terms on log.path (size: 10)
```

### Status Code Distribution
```
Index: phishing-detection-api-*
Metric: Count
Bucket: Terms on log.status_code
```

## Troubleshooting

### No logs in Kibana
1. Check Filebeat is running: `kubectl get daemonset filebeat -n phishing-detection`
2. Check Logstash is receiving: `kubectl logs -n phishing-detection -l app=logstash`
3. Check indices exist: `curl http://localhost:9200/_cat/indices?v`
4. Verify index patterns in Kibana

### High memory usage
1. Reduce heap size in Elasticsearch
2. Decrease retention period (90d → 30d)
3. Reduce number of replicas

### Slow queries
1. Use specific index patterns
2. Add time range filters
3. Limit result size
4. Check cluster health

## Maintenance Tasks

### Daily
- Monitor cluster health
- Check error rates
- Review slow queries

### Weekly
- Review disk usage
- Check ILM policy execution
- Analyze performance trends

### Monthly
- Review retention policies
- Optimize index mappings
- Update dashboards

## Emergency Procedures

### Elasticsearch cluster red
```bash
# Check cluster health
kubectl exec -n phishing-detection elasticsearch-0 -- \
  curl -s http://localhost:9200/_cluster/health?pretty

# Check shard allocation
kubectl exec -n phishing-detection elasticsearch-0 -- \
  curl -s http://localhost:9200/_cat/shards?v

# Restart pods if needed
kubectl rollout restart statefulset/elasticsearch -n phishing-detection
```

### Disk space full
```bash
# Check disk usage
kubectl exec -n phishing-detection elasticsearch-0 -- df -h

# Delete old indices manually
curl -X DELETE "http://localhost:9200/phishing-detection-*-2024.01.01"

# Force ILM execution
curl -X POST "http://localhost:9200/_ilm/start"
```

### Logstash not processing
```bash
# Check Logstash status
kubectl logs -n phishing-detection -l app=logstash --tail=100

# Restart Logstash
kubectl rollout restart deployment/logstash -n phishing-detection

# Check pipeline configuration
kubectl get configmap logstash-config -n phishing-detection -o yaml
```

## Performance Metrics

### Target Metrics
- Log ingestion rate: >1000 logs/sec
- Query response time: <1s for recent logs
- Indexing latency: <5s
- Cluster health: Green
- Disk usage: <80%

### Alert Thresholds
- Error rate: >1% of total requests
- Response time P95: >200ms
- Response time P99: >500ms
- Disk usage: >85%
- Cluster health: Yellow or Red

## Configuration Files

| File | Purpose |
|------|---------|
| elasticsearch-deployment.yaml | Elasticsearch StatefulSet |
| logstash-deployment.yaml | Logstash Deployment + ConfigMap |
| kibana-deployment.yaml | Kibana Deployment + Ingress |
| filebeat-daemonset.yaml | Filebeat DaemonSet + RBAC |
| elasticsearch-ilm-policy.yaml | ILM policy + index templates |
| kibana-dashboards.json | Dashboard configurations |

## Support Resources

- Full Documentation: `docs/CENTRALIZED_LOGGING.md`
- Elasticsearch Docs: https://www.elastic.co/guide/en/elasticsearch/reference/current/
- Logstash Docs: https://www.elastic.co/guide/en/logstash/current/
- Kibana Docs: https://www.elastic.co/guide/en/kibana/current/
- Filebeat Docs: https://www.elastic.co/guide/en/beats/filebeat/current/

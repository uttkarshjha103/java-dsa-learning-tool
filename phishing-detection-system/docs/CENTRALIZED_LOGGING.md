# Centralized Logging with ELK Stack

## Overview

The Phishing Detection System uses the ELK (Elasticsearch, Logstash, Kibana) stack for centralized logging, providing comprehensive visibility into system operations, performance, and security events.

## Architecture

```
┌─────────────────┐
│  FastAPI Pods   │
│  (JSON Logs)    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│    Filebeat     │ ◄── DaemonSet on each node
│  (Log Shipper)  │     Collects container logs
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│    Logstash     │ ◄── Parses, enriches, filters
│  (Processing)   │     Redacts PII
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Elasticsearch   │ ◄── Stores logs with ILM
│  (Storage)      │     90-day retention
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│     Kibana      │ ◄── Visualization & dashboards
│ (Visualization) │     Query interface
└─────────────────┘
```

## Components

### 1. Elasticsearch

**Purpose**: Distributed search and analytics engine for log storage

**Configuration**:
- 3-node cluster for high availability
- 10GB storage per node (configurable)
- Index Lifecycle Management (ILM) with 90-day retention
- Separate indices for different log types:
  - `phishing-detection-api-*` - API requests/responses
  - `phishing-detection-errors-*` - Errors and exceptions
  - `phishing-detection-detection-*` - Detection engine operations
  - `phishing-detection-external-*` - External API calls

**Resource Requirements**:
- Memory: 2Gi per pod
- CPU: 500m-1000m per pod
- Storage: 10Gi per pod (expandable)

### 2. Logstash

**Purpose**: Log processing pipeline for parsing, enrichment, and filtering

**Features**:
- JSON log parsing
- PII redaction (emails, phone numbers, credit cards, SSNs)
- Request correlation with trace IDs
- Log categorization (API, errors, detection, external)
- Performance metric extraction
- Kubernetes metadata enrichment

**Resource Requirements**:
- Memory: 1Gi per pod
- CPU: 500m-1000m per pod
- Replicas: 2 for high availability

### 3. Kibana

**Purpose**: Web interface for log visualization and analysis

**Features**:
- Interactive dashboards
- Advanced query interface
- Real-time log streaming
- Alert configuration
- Dashboard export/import

**Access**:
- Internal: `http://kibana.phishing-detection.svc.cluster.local:5601`
- External: Configure Ingress or port-forward

**Resource Requirements**:
- Memory: 1-2Gi
- CPU: 500m-1000m

### 4. Filebeat

**Purpose**: Lightweight log shipper running on each Kubernetes node

**Configuration**:
- DaemonSet deployment (one pod per node)
- Collects logs from all containers in `phishing-detection` namespace
- Adds Kubernetes metadata (pod, namespace, container)
- Ships logs to Logstash for processing

**Resource Requirements**:
- Memory: 200-500Mi per pod
- CPU: 100m-500m per pod

## Deployment

### Prerequisites

- Kubernetes cluster (v1.20+)
- kubectl configured
- Sufficient cluster resources (minimum 8GB RAM, 4 CPU cores)
- StorageClass configured for persistent volumes

### Quick Start

```bash
cd phishing-detection-system/k8s

# Deploy entire ELK stack
./deploy-elk-stack.sh

# Or deploy components individually
kubectl apply -f elasticsearch-deployment.yaml
kubectl apply -f logstash-deployment.yaml
kubectl apply -f kibana-deployment.yaml
kubectl apply -f filebeat-daemonset.yaml
kubectl apply -f elasticsearch-ilm-policy.yaml
```

### Verify Deployment

```bash
# Check all ELK components
kubectl get pods -n phishing-detection -l 'app in (elasticsearch,logstash,kibana,filebeat)'

# Check Elasticsearch cluster health
kubectl port-forward -n phishing-detection svc/elasticsearch 9200:9200
curl http://localhost:9200/_cluster/health

# Access Kibana
kubectl port-forward -n phishing-detection svc/kibana 5601:5601
# Open http://localhost:5601 in browser
```

## Log Format

### Structured JSON Logging

All application logs are formatted as JSON for easy parsing:

```json
{
  "timestamp": "2024-01-15T10:30:45.123456",
  "level": "INFO",
  "logger": "app.api.v1.analyze",
  "message": "URL analysis completed",
  "module": "analyze",
  "function": "analyze_url",
  "line": 42,
  "request_id": "req-abc123",
  "user_id": "user-456",
  "path": "/api/v1/analyze/url",
  "method": "POST",
  "status_code": 200,
  "duration_ms": 85.3
}
```

### Log Levels

- **DEBUG**: Detailed diagnostic information
- **INFO**: General informational messages
- **WARNING**: Warning messages for potentially harmful situations
- **ERROR**: Error events that might still allow the application to continue
- **CRITICAL**: Critical events that may cause the application to abort

### Log Categories

Logs are automatically categorized by Logstash:

1. **api_request**: API requests and responses
   - Path, method, status code
   - Response times
   - User information

2. **error**: Errors and exceptions
   - Error messages
   - Stack traces
   - Exception details

3. **detection_engine**: Detection engine operations
   - NLP analysis
   - URL analysis
   - Visual detection
   - Graph analysis

4. **external_api**: External API calls
   - Gemini API
   - MISP
   - AlienVault OTX
   - Response times

## PII Redaction

Logstash automatically redacts Personally Identifiable Information (PII):

- **Email addresses**: `user@example.com` → `[EMAIL_REDACTED]`
- **Phone numbers**: `555-123-4567` → `[PHONE_REDACTED]`
- **Credit cards**: `4111-1111-1111-1111` → `[CC_REDACTED]`
- **SSN**: `123-45-6789` → `[SSN_REDACTED]`
- **IP addresses**: `192.168.1.100` → `192.168.1.XXX` (partial redaction)

## Kibana Dashboards

### Pre-configured Dashboards

1. **API Requests & Responses**
   - Request volume over time
   - HTTP status code distribution
   - Response time distribution
   - Slowest endpoints
   - Average response time

2. **Errors & Exceptions**
   - Error rate over time
   - Error type distribution
   - Recent errors with stack traces
   - Total error count

3. **Detection Engine Operations**
   - Detection operations over time
   - Component distribution
   - Detection time distribution
   - Recent operations

4. **External API Calls**
   - External API call volume
   - API distribution
   - Response times
   - Failed calls

5. **Security Audit Logs**
   - Authentication events
   - Failed login attempts
   - Rate limit violations
   - User activity

6. **Performance Metrics**
   - Request volume
   - P95/P99 response times
   - Requests per second
   - Pod distribution

### Creating Index Patterns

1. Access Kibana: `http://localhost:5601`
2. Navigate to **Stack Management** → **Index Patterns**
3. Create patterns:
   - `phishing-detection-api-*`
   - `phishing-detection-errors-*`
   - `phishing-detection-detection-*`
   - `phishing-detection-external-*`
4. Set `@timestamp` as the time field

### Importing Dashboards

```bash
# Import dashboard configurations
# (Manual process through Kibana UI)
# 1. Go to Stack Management → Saved Objects
# 2. Import kibana-dashboards.json
# 3. Resolve any conflicts
```

## Querying Logs

### Kibana Query Language (KQL)

```
# Find all errors
log.level: ERROR

# Find slow API requests (>100ms)
log.duration_ms > 100 AND log_category: api_request

# Find logs for specific user
log.user_id: "user-123"

# Find logs with specific request ID
log.request_id: "req-abc123"

# Find external API failures
log_category: external_api AND log.level: ERROR

# Find authentication failures
log.logger: *auth* AND log.level: WARNING
```

### Elasticsearch Query DSL

```bash
# Query via API
curl -X GET "http://localhost:9200/phishing-detection-api-*/_search" \
  -H 'Content-Type: application/json' \
  -d '{
    "query": {
      "bool": {
        "must": [
          { "range": { "@timestamp": { "gte": "now-1h" } } },
          { "term": { "log.level": "ERROR" } }
        ]
      }
    },
    "size": 10,
    "sort": [{ "@timestamp": "desc" }]
  }'
```

## Index Lifecycle Management (ILM)

### Retention Policy

Logs are retained for **90 days** with the following lifecycle:

1. **Hot Phase** (0-7 days)
   - Active indexing and searching
   - Rollover at 50GB or 1 day
   - High priority

2. **Warm Phase** (7-30 days)
   - Read-only
   - Shrink to 1 shard
   - Force merge segments
   - Medium priority

3. **Cold Phase** (30-90 days)
   - Frozen for reduced resource usage
   - Searchable but slower
   - Low priority

4. **Delete Phase** (90+ days)
   - Automatically deleted

### Modifying Retention

Edit the ILM policy in `elasticsearch-ilm-policy.yaml`:

```yaml
"delete": {
  "min_age": "180d",  # Change to 180 days
  "actions": {
    "delete": {}
  }
}
```

Then reapply:
```bash
kubectl apply -f elasticsearch-ilm-policy.yaml
```

## Troubleshooting

### Elasticsearch Issues

```bash
# Check cluster health
kubectl exec -n phishing-detection elasticsearch-0 -- \
  curl -s http://localhost:9200/_cluster/health?pretty

# Check node status
kubectl exec -n phishing-detection elasticsearch-0 -- \
  curl -s http://localhost:9200/_cat/nodes?v

# Check indices
kubectl exec -n phishing-detection elasticsearch-0 -- \
  curl -s http://localhost:9200/_cat/indices?v

# View logs
kubectl logs -n phishing-detection elasticsearch-0
```

### Logstash Issues

```bash
# Check Logstash status
kubectl exec -n phishing-detection <logstash-pod> -- \
  curl -s http://localhost:9600/_node/stats?pretty

# View pipeline stats
kubectl exec -n phishing-detection <logstash-pod> -- \
  curl -s http://localhost:9600/_node/stats/pipelines?pretty

# View logs
kubectl logs -n phishing-detection -l app=logstash
```

### Filebeat Issues

```bash
# Check Filebeat status
kubectl get daemonset filebeat -n phishing-detection

# View logs from specific node
kubectl logs -n phishing-detection <filebeat-pod>

# Check if logs are being shipped
kubectl exec -n phishing-detection <filebeat-pod> -- \
  filebeat test output
```

### Common Issues

1. **No logs appearing in Kibana**
   - Check Filebeat is running on all nodes
   - Verify Logstash is receiving logs
   - Check Elasticsearch indices exist
   - Verify index patterns in Kibana

2. **High memory usage**
   - Reduce Elasticsearch heap size
   - Decrease log retention period
   - Reduce number of replicas

3. **Slow queries**
   - Add more Elasticsearch nodes
   - Optimize index mappings
   - Use index patterns to limit search scope

## Performance Tuning

### Elasticsearch

```yaml
# Increase heap size for better performance
env:
  - name: ES_JAVA_OPTS
    value: "-Xms2g -Xmx2g"  # Increase from 1g to 2g
```

### Logstash

```yaml
# Increase worker threads
env:
  - name: PIPELINE_WORKERS
    value: "4"
  - name: PIPELINE_BATCH_SIZE
    value: "250"
```

### Filebeat

```yaml
# Adjust batch size
filebeat.inputs:
  - type: container
    max_bytes: 10485760  # 10MB
    harvester_buffer_size: 16384
```

## Security Considerations

### Authentication

For production, enable Elasticsearch security:

```yaml
env:
  - name: xpack.security.enabled
    value: "true"
  - name: ELASTIC_PASSWORD
    valueFrom:
      secretKeyRef:
        name: elastic-credentials
        key: password
```

### Network Policies

Restrict access to ELK components:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: elk-network-policy
spec:
  podSelector:
    matchLabels:
      app: elasticsearch
  ingress:
    - from:
      - podSelector:
          matchLabels:
            app: logstash
      - podSelector:
          matchLabels:
            app: kibana
```

### TLS/SSL

Enable encryption for production:

```yaml
env:
  - name: xpack.security.http.ssl.enabled
    value: "true"
  - name: xpack.security.transport.ssl.enabled
    value: "true"
```

## Monitoring

### Elasticsearch Metrics

- Cluster health status
- Node CPU/memory usage
- Index size and document count
- Query performance
- Indexing rate

### Logstash Metrics

- Events received/processed
- Pipeline throughput
- Filter execution time
- Output success rate

### Filebeat Metrics

- Log files harvested
- Events published
- Output errors
- Registry size

## Backup and Recovery

### Elasticsearch Snapshots

```bash
# Create snapshot repository
curl -X PUT "http://localhost:9200/_snapshot/backup_repo" \
  -H 'Content-Type: application/json' \
  -d '{
    "type": "fs",
    "settings": {
      "location": "/usr/share/elasticsearch/backup"
    }
  }'

# Create snapshot
curl -X PUT "http://localhost:9200/_snapshot/backup_repo/snapshot_1?wait_for_completion=true"

# Restore snapshot
curl -X POST "http://localhost:9200/_snapshot/backup_repo/snapshot_1/_restore"
```

### Automated Backups

Configure CronJob for regular snapshots (see `cronjob-backup.yaml`).

## Cost Optimization

1. **Reduce retention period**: Change from 90 to 30 days
2. **Use cold tier**: Move old logs to cheaper storage
3. **Reduce replicas**: Use 0 replicas for non-critical logs
4. **Compress indices**: Enable best_compression codec
5. **Limit log verbosity**: Use INFO level instead of DEBUG

## References

- [Elasticsearch Documentation](https://www.elastic.co/guide/en/elasticsearch/reference/current/index.html)
- [Logstash Documentation](https://www.elastic.co/guide/en/logstash/current/index.html)
- [Kibana Documentation](https://www.elastic.co/guide/en/kibana/current/index.html)
- [Filebeat Documentation](https://www.elastic.co/guide/en/beats/filebeat/current/index.html)
- [Index Lifecycle Management](https://www.elastic.co/guide/en/elasticsearch/reference/current/index-lifecycle-management.html)

# ELK Stack Deployment for Phishing Detection System

## Overview

This directory contains Kubernetes manifests for deploying a complete ELK (Elasticsearch, Logstash, Kibana) stack with Filebeat for centralized logging.

## Components

### Core Components

1. **Elasticsearch** (`elasticsearch-deployment.yaml`)
   - 3-node StatefulSet for high availability
   - 10GB persistent storage per node
   - Cluster name: `phishing-detection-logs`

2. **Logstash** (`logstash-deployment.yaml`)
   - 2 replicas for load balancing
   - JSON log parsing with PII redaction
   - Log categorization and enrichment
   - Kubernetes metadata injection

3. **Kibana** (`kibana-deployment.yaml`)
   - Single replica deployment
   - Web UI for log visualization
   - Ingress configuration included

4. **Filebeat** (`filebeat-daemonset.yaml`)
   - DaemonSet (runs on every node)
   - Collects container logs
   - Adds Kubernetes metadata
   - Ships to Logstash

### Supporting Components

5. **ILM Policy** (`elasticsearch-ilm-policy.yaml`)
   - 90-day log retention
   - Hot/Warm/Cold/Delete phases
   - Index templates for log types
   - Automated lifecycle management

6. **Dashboards** (`kibana-dashboards.json`)
   - Pre-configured dashboard definitions
   - API requests, errors, performance metrics
   - Security audit logs

## Prerequisites

- Kubernetes cluster (v1.20+)
- kubectl configured and authenticated
- Minimum resources:
  - 8GB RAM available
  - 4 CPU cores available
  - 30GB storage available
- StorageClass configured (default: `standard`)

## Quick Deployment

### Option 1: Automated Script

```bash
# Make script executable (Linux/Mac)
chmod +x deploy-elk-stack.sh

# Run deployment
./deploy-elk-stack.sh
```

### Option 2: Manual Deployment

```bash
# 1. Create namespace (if not exists)
kubectl create namespace phishing-detection

# 2. Deploy Elasticsearch
kubectl apply -f elasticsearch-deployment.yaml

# 3. Wait for Elasticsearch to be ready
kubectl wait --for=condition=ready pod -l app=elasticsearch -n phishing-detection --timeout=300s

# 4. Deploy Logstash
kubectl apply -f logstash-deployment.yaml

# 5. Wait for Logstash to be ready
kubectl wait --for=condition=ready pod -l app=logstash -n phishing-detection --timeout=180s

# 6. Deploy Kibana
kubectl apply -f kibana-deployment.yaml

# 7. Wait for Kibana to be ready
kubectl wait --for=condition=ready pod -l app=kibana -n phishing-detection --timeout=300s

# 8. Deploy Filebeat
kubectl apply -f filebeat-daemonset.yaml

# 9. Setup ILM policies
kubectl apply -f elasticsearch-ilm-policy.yaml

# 10. Wait for ILM setup to complete
kubectl wait --for=condition=complete job/elasticsearch-ilm-setup -n phishing-detection --timeout=120s
```

## Verification

### Check Deployment Status

```bash
# Check all pods
kubectl get pods -n phishing-detection -l 'app in (elasticsearch,logstash,kibana,filebeat)'

# Check services
kubectl get svc -n phishing-detection

# Check persistent volumes
kubectl get pvc -n phishing-detection
```

### Verify Elasticsearch

```bash
# Port forward
kubectl port-forward -n phishing-detection svc/elasticsearch 9200:9200

# Check cluster health (in another terminal)
curl http://localhost:9200/_cluster/health?pretty

# Expected output:
# {
#   "cluster_name" : "phishing-detection-logs",
#   "status" : "green",
#   "number_of_nodes" : 3,
#   ...
# }
```

### Verify Kibana

```bash
# Port forward
kubectl port-forward -n phishing-detection svc/kibana 5601:5601

# Open browser
# http://localhost:5601
```

### Verify Log Flow

```bash
# Check if logs are being indexed
curl http://localhost:9200/_cat/indices?v

# Should see indices like:
# phishing-detection-api-2024.01.15
# phishing-detection-errors-2024.01.15
```

## Configuration

### Elasticsearch Configuration

Edit `elasticsearch-deployment.yaml`:

```yaml
# Change cluster size
replicas: 3  # Change to 1 for development

# Change storage size
storage: 10Gi  # Increase for production

# Change memory allocation
env:
  - name: ES_JAVA_OPTS
    value: "-Xms1g -Xmx1g"  # Adjust heap size
```

### Logstash Configuration

Edit `logstash-deployment.yaml` ConfigMap:

```yaml
data:
  logstash.conf: |
    # Modify filters, add custom parsing
    filter {
      # Your custom filters here
    }
```

### Filebeat Configuration

Edit `filebeat-daemonset.yaml` ConfigMap:

```yaml
data:
  filebeat.yml: |
    # Modify input configuration
    filebeat.inputs:
      - type: container
        # Your custom configuration
```

### ILM Policy

Edit `elasticsearch-ilm-policy.yaml`:

```bash
# Change retention period
"delete": {
  "min_age": "90d",  # Change to desired retention
  "actions": {
    "delete": {}
  }
}
```

## Accessing Services

### Kibana

**Local Access (Port Forward)**:
```bash
kubectl port-forward -n phishing-detection svc/kibana 5601:5601
# Access: http://localhost:5601
```

**Ingress Access**:
```bash
# Add to /etc/hosts
echo "127.0.0.1 kibana.phishing-detection.local" | sudo tee -a /etc/hosts

# Access: http://kibana.phishing-detection.local
```

### Elasticsearch

**Local Access**:
```bash
kubectl port-forward -n phishing-detection svc/elasticsearch 9200:9200
# Access: http://localhost:9200
```

**Internal Access** (from pods):
```
http://elasticsearch.phishing-detection.svc.cluster.local:9200
```

### Logstash

**Internal Access** (from Filebeat):
```
logstash.phishing-detection.svc.cluster.local:5044
```

## Post-Deployment Setup

### 1. Create Index Patterns in Kibana

1. Open Kibana: http://localhost:5601
2. Go to **Stack Management** → **Index Patterns**
3. Click **Create index pattern**
4. Create patterns:
   - `phishing-detection-api-*`
   - `phishing-detection-errors-*`
   - `phishing-detection-detection-*`
   - `phishing-detection-external-*`
5. Select `@timestamp` as time field

### 2. Import Dashboards

1. Go to **Stack Management** → **Saved Objects**
2. Click **Import**
3. Select `kibana-dashboards.json`
4. Resolve any conflicts
5. Navigate to **Dashboard** to view

### 3. Configure Alerts (Optional)

1. Go to **Stack Management** → **Rules and Connectors**
2. Create alert rules for:
   - High error rate
   - Slow response times
   - Failed authentication attempts
   - Disk space warnings

## Troubleshooting

### Elasticsearch Pods Not Starting

```bash
# Check pod status
kubectl describe pod elasticsearch-0 -n phishing-detection

# Common issues:
# 1. Insufficient resources
# 2. PVC not bound
# 3. vm.max_map_count too low (requires node configuration)

# Fix vm.max_map_count on nodes:
# sudo sysctl -w vm.max_map_count=262144
```

### Logstash Not Processing Logs

```bash
# Check Logstash logs
kubectl logs -n phishing-detection -l app=logstash --tail=100

# Check if Logstash can reach Elasticsearch
kubectl exec -n phishing-detection <logstash-pod> -- \
  curl -s http://elasticsearch:9200/_cluster/health
```

### Filebeat Not Shipping Logs

```bash
# Check Filebeat logs
kubectl logs -n phishing-detection -l app=filebeat --tail=50

# Check if Filebeat can reach Logstash
kubectl exec -n phishing-detection <filebeat-pod> -- \
  nc -zv logstash 5044
```

### No Logs in Kibana

```bash
# 1. Check if indices exist
curl http://localhost:9200/_cat/indices?v

# 2. Check if Filebeat is running
kubectl get daemonset filebeat -n phishing-detection

# 3. Check if application is logging
kubectl logs -n phishing-detection -l app=phishing-detection-api --tail=20

# 4. Verify index patterns in Kibana
```

## Scaling

### Scale Elasticsearch

```bash
# Scale to 5 nodes
kubectl scale statefulset elasticsearch -n phishing-detection --replicas=5

# Wait for new nodes to join
kubectl wait --for=condition=ready pod -l app=elasticsearch -n phishing-detection --timeout=300s
```

### Scale Logstash

```bash
# Scale to 4 replicas
kubectl scale deployment logstash -n phishing-detection --replicas=4
```

## Backup and Recovery

### Create Elasticsearch Snapshot

```bash
# Port forward to Elasticsearch
kubectl port-forward -n phishing-detection svc/elasticsearch 9200:9200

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
curl -X PUT "http://localhost:9200/_snapshot/backup_repo/snapshot_$(date +%Y%m%d)?wait_for_completion=true"
```

### Restore from Snapshot

```bash
# List snapshots
curl -X GET "http://localhost:9200/_snapshot/backup_repo/_all?pretty"

# Restore snapshot
curl -X POST "http://localhost:9200/_snapshot/backup_repo/snapshot_20240115/_restore"
```

## Cleanup

### Remove ELK Stack

```bash
# Delete all ELK components
kubectl delete -f elasticsearch-deployment.yaml
kubectl delete -f logstash-deployment.yaml
kubectl delete -f kibana-deployment.yaml
kubectl delete -f filebeat-daemonset.yaml
kubectl delete -f elasticsearch-ilm-policy.yaml

# Delete PVCs (WARNING: This deletes all log data)
kubectl delete pvc -n phishing-detection -l app=elasticsearch
```

### Remove Namespace

```bash
# WARNING: This deletes everything in the namespace
kubectl delete namespace phishing-detection
```

## Resource Requirements

### Minimum (Development)

- Elasticsearch: 1 node, 2GB RAM, 1 CPU, 10GB storage
- Logstash: 1 replica, 1GB RAM, 0.5 CPU
- Kibana: 1 replica, 1GB RAM, 0.5 CPU
- Filebeat: 200MB RAM, 0.1 CPU per node

**Total**: ~5GB RAM, 2.5 CPU, 10GB storage

### Recommended (Production)

- Elasticsearch: 3 nodes, 4GB RAM each, 2 CPU each, 50GB storage each
- Logstash: 2 replicas, 2GB RAM each, 1 CPU each
- Kibana: 1 replica, 2GB RAM, 1 CPU
- Filebeat: 500MB RAM, 0.5 CPU per node

**Total**: ~20GB RAM, 10 CPU, 150GB storage

## Security Considerations

### Enable Authentication (Production)

Edit `elasticsearch-deployment.yaml`:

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

### Enable TLS/SSL

```yaml
env:
  - name: xpack.security.http.ssl.enabled
    value: "true"
  - name: xpack.security.transport.ssl.enabled
    value: "true"
```

### Network Policies

Apply network policies to restrict access:

```bash
kubectl apply -f network-policy.yaml
```

## Monitoring

### Elasticsearch Metrics

```bash
# Cluster stats
curl http://localhost:9200/_cluster/stats?pretty

# Node stats
curl http://localhost:9200/_nodes/stats?pretty

# Index stats
curl http://localhost:9200/_stats?pretty
```

### Logstash Metrics

```bash
# Node info
kubectl exec -n phishing-detection <logstash-pod> -- \
  curl -s http://localhost:9600/_node?pretty

# Pipeline stats
kubectl exec -n phishing-detection <logstash-pod> -- \
  curl -s http://localhost:9600/_node/stats/pipelines?pretty
```

## Support

For detailed documentation, see:
- Full Documentation: `../docs/CENTRALIZED_LOGGING.md`
- Quick Reference: `../docs/LOGGING_QUICK_REFERENCE.md`
- Kubernetes Deployment Guide: `KUBERNETES_DEPLOYMENT.md`

For issues or questions:
1. Check logs: `kubectl logs -n phishing-detection <pod-name>`
2. Check events: `kubectl get events -n phishing-detection`
3. Review documentation in `docs/` directory

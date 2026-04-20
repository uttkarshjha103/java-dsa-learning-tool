# Operations Runbook

## Overview

This runbook provides day-to-day operational procedures for managing the Phishing Detection System. Use these procedures for routine maintenance, configuration changes, and common operational tasks.

## Table of Contents

1. [Starting and Stopping Services](#starting-and-stopping-services)
2. [Scaling Services](#scaling-services)
3. [Updating Configurations](#updating-configurations)
4. [Certificate Management](#certificate-management)
5. [Database Operations](#database-operations)
6. [Cache Management](#cache-management)
7. [Log Management](#log-management)
8. [Common Troubleshooting](#common-troubleshooting)

---

## Starting and Stopping Services

### Start All Services

```bash
# Start from stopped state
kubectl scale deployment phishing-api --replicas=3 -n phishing-detection
kubectl scale deployment mongodb --replicas=1 -n phishing-detection
kubectl scale deployment redis --replicas=1 -n phishing-detection

# Verify all services started
kubectl get pods -n phishing-detection
```

### Stop All Services

```bash
# Stop all services (for maintenance)
kubectl scale deployment phishing-api --replicas=0 -n phishing-detection
kubectl scale deployment mongodb --replicas=0 -n phishing-detection
kubectl scale deployment redis --replicas=0 -n phishing-detection

# Verify all services stopped
kubectl get pods -n phishing-detection
```

### Restart API Service

```bash
# Rolling restart (zero downtime)
kubectl rollout restart deployment/phishing-api -n phishing-detection

# Monitor restart progress
kubectl rollout status deployment/phishing-api -n phishing-detection

# Verify pods are running
kubectl get pods -l app=phishing-api -n phishing-detection
```

### Restart Database

**⚠️ WARNING: This will cause brief downtime**

```bash
# Stop API first to prevent connection errors
kubectl scale deployment phishing-api --replicas=0 -n phishing-detection

# Restart MongoDB
kubectl rollout restart deployment/mongodb -n phishing-detection

# Wait for MongoDB to be ready
kubectl wait --for=condition=ready pod -l app=mongodb \
  -n phishing-detection --timeout=300s

# Restart API
kubectl scale deployment phishing-api --replicas=3 -n phishing-detection
```

### Restart Cache

```bash
# Restart Redis (API will handle reconnection)
kubectl rollout restart deployment/redis -n phishing-detection

# Wait for Redis to be ready
kubectl wait --for=condition=ready pod -l app=redis \
  -n phishing-detection --timeout=300s

# Verify Redis is working
kubectl exec -it deployment/redis -n phishing-detection -- \
  redis-cli -a "$REDIS_PASSWORD" ping
```

---

## Scaling Services

### Manual Scaling

#### Scale API Horizontally

```bash
# Scale to specific number of replicas
kubectl scale deployment phishing-api --replicas=5 -n phishing-detection

# Verify scaling
kubectl get pods -l app=phishing-api -n phishing-detection

# Check HPA status
kubectl get hpa -n phishing-detection
```

#### Scale API Vertically

```bash
# Increase CPU and memory
kubectl set resources deployment phishing-api -n phishing-detection \
  --requests=cpu=2,memory=4Gi \
  --limits=cpu=4,memory=8Gi

# Pods will be recreated with new resources
kubectl rollout status deployment/phishing-api -n phishing-detection
```

### Auto-Scaling Configuration

#### View Current HPA Settings

```bash
# Get HPA details
kubectl get hpa phishing-api-hpa -n phishing-detection

# Describe HPA
kubectl describe hpa phishing-api-hpa -n phishing-detection
```

#### Modify HPA Settings

```bash
# Edit HPA
kubectl edit hpa phishing-api-hpa -n phishing-detection

# Or apply updated configuration
kubectl apply -f - <<EOF
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: phishing-api-hpa
  namespace: phishing-detection
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: phishing-api
  minReplicas: 5
  maxReplicas: 20
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 60
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 70
EOF
```

#### Disable Auto-Scaling

```bash
# Delete HPA
kubectl delete hpa phishing-api-hpa -n phishing-detection

# Scale manually
kubectl scale deployment phishing-api --replicas=3 -n phishing-detection
```

#### Re-enable Auto-Scaling

```bash
# Reapply HPA
kubectl apply -f k8s/hpa.yaml
```

### Scaling Database Storage

```bash
# Check current storage usage
kubectl exec -it deployment/mongodb -n phishing-detection -- df -h

# Expand PVC (if storage class supports it)
kubectl patch pvc mongodb-data-pvc -n phishing-detection \
  -p '{"spec":{"resources":{"requests":{"storage":"100Gi"}}}}'

# Verify expansion
kubectl get pvc mongodb-data-pvc -n phishing-detection
```

---

## Updating Configurations

### Update Environment Variables

```bash
# Edit ConfigMap
kubectl edit configmap phishing-api-config -n phishing-detection

# Or apply updated ConfigMap
kubectl apply -f configmap.yaml

# Restart pods to pick up changes
kubectl rollout restart deployment/phishing-api -n phishing-detection
```

### Update Secrets

```bash
# Update specific secret value
kubectl create secret generic phishing-api-secrets \
  --from-literal=GEMINI_API_KEY="new-api-key" \
  --dry-run=client -o yaml | kubectl apply -f -

# Or use the update script
./k8s/update-secrets.sh

# Restart pods to pick up new secrets
kubectl rollout restart deployment/phishing-api -n phishing-detection
```

### Update API Image

```bash
# Update to new version
kubectl set image deployment/phishing-api \
  api=phishing-detection-api:v2.0.0 \
  -n phishing-detection

# Monitor rollout
kubectl rollout status deployment/phishing-api -n phishing-detection

# Verify new version
kubectl get pods -l app=phishing-api -n phishing-detection \
  -o jsonpath='{.items[0].spec.containers[0].image}'
```

### Update Resource Limits

```bash
# Update CPU limits
kubectl set resources deployment phishing-api -n phishing-detection \
  --limits=cpu=4000m

# Update memory limits
kubectl set resources deployment phishing-api -n phishing-detection \
  --limits=memory=8Gi

# Update both
kubectl set resources deployment phishing-api -n phishing-detection \
  --requests=cpu=2,memory=4Gi \
  --limits=cpu=4,memory=8Gi
```

### Update Ingress Configuration

```bash
# Edit ingress
kubectl edit ingress phishing-api-ingress -n phishing-detection

# Or apply updated ingress
kubectl apply -f k8s/ingress.yaml

# Verify ingress updated
kubectl describe ingress phishing-api-ingress -n phishing-detection
```

---

## Certificate Management

### Check Certificate Expiry

```bash
# Check TLS certificate
kubectl get certificate -n phishing-detection

# Describe certificate
kubectl describe certificate phishing-api-tls -n phishing-detection

# Check expiry date
kubectl get secret phishing-api-tls -n phishing-detection \
  -o jsonpath='{.data.tls\.crt}' | base64 -d | openssl x509 -noout -dates
```

### Manual Certificate Renewal

```bash
# Delete certificate (cert-manager will recreate)
kubectl delete certificate phishing-api-tls -n phishing-detection

# Wait for renewal
kubectl get certificate -n phishing-detection -w

# Verify new certificate
kubectl describe certificate phishing-api-tls -n phishing-detection
```

### Update Certificate

```bash
# Create new certificate secret
kubectl create secret tls phishing-api-tls \
  --cert=path/to/tls.crt \
  --key=path/to/tls.key \
  -n phishing-detection \
  --dry-run=client -o yaml | kubectl apply -f -

# Restart ingress controller to pick up new cert
kubectl rollout restart deployment ingress-nginx-controller -n ingress-nginx
```

### Certificate Rotation Schedule

**Automated (cert-manager):**
- Certificates auto-renew 30 days before expiry
- No manual intervention required
- Monitor cert-manager logs for issues

**Manual Rotation:**
- Rotate every 90 days
- Schedule during maintenance window
- Test certificate before applying

---

## Database Operations

### Backup Database

#### Manual Backup

```bash
# Create immediate backup
kubectl create job --from=cronjob/mongodb-backup \
  mongodb-backup-$(date +%Y%m%d-%H%M%S) -n phishing-detection

# Wait for backup to complete
kubectl wait --for=condition=complete \
  job/mongodb-backup-$(date +%Y%m%d-%H%M%S) \
  -n phishing-detection --timeout=600s

# Check backup logs
kubectl logs job/mongodb-backup-$(date +%Y%m%d-%H%M%S) -n phishing-detection
```

#### Verify Backup

```bash
# List backups
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  ls -lh /backup

# Check backup size
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  du -sh /backup/*
```

### Restore Database

**⚠️ WARNING: This will overwrite current data**

```bash
# 1. Stop API to prevent writes
kubectl scale deployment phishing-api --replicas=0 -n phishing-detection

# 2. List available backups
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  ls -la /backup

# 3. Restore from specific backup
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  mongorestore \
    --host=localhost \
    --port=27017 \
    --username=admin \
    --password="$MONGODB_PASSWORD" \
    --authenticationDatabase=admin \
    --db=phishing_detection \
    --drop \
    /backup/mongodb_backup_YYYYMMDD_HHMMSS/phishing_detection

# 4. Verify restore
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  mongosh -u admin -p "$MONGODB_PASSWORD" --authenticationDatabase admin \
  --eval "db.getSiblingDB('phishing_detection').stats()"

# 5. Restart API
kubectl scale deployment phishing-api --replicas=3 -n phishing-detection
```

### Database Maintenance

#### Compact Collections

```bash
# Compact specific collection
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  mongosh -u admin -p "$MONGODB_PASSWORD" --authenticationDatabase admin <<EOF
use phishing_detection
db.runCommand({compact: 'url_analyses'})
db.runCommand({compact: 'email_analyses'})
db.runCommand({compact: 'threat_intelligence'})
EOF
```

#### Rebuild Indexes

```bash
# Rebuild all indexes
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  mongosh -u admin -p "$MONGODB_PASSWORD" --authenticationDatabase admin <<EOF
use phishing_detection
db.url_analyses.reIndex()
db.email_analyses.reIndex()
db.threat_intelligence.reIndex()
EOF
```

#### Check Database Size

```bash
# Get database statistics
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  mongosh -u admin -p "$MONGODB_PASSWORD" --authenticationDatabase admin \
  --eval "db.getSiblingDB('phishing_detection').stats(1024*1024)"
```

#### Clean Old Data

```bash
# Delete old URL analyses (older than 90 days)
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  mongosh -u admin -p "$MONGODB_PASSWORD" --authenticationDatabase admin <<EOF
use phishing_detection
db.url_analyses.deleteMany({
  timestamp: { \$lt: new Date(Date.now() - 90*24*60*60*1000) }
})
EOF

# Delete old email analyses (older than 90 days)
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  mongosh -u admin -p "$MONGODB_PASSWORD" --authenticationDatabase admin <<EOF
use phishing_detection
db.email_analyses.deleteMany({
  timestamp: { \$lt: new Date(Date.now() - 90*24*60*60*1000) }
})
EOF
```

---

## Cache Management

### Clear Cache

```bash
# Clear all cache
kubectl exec -it deployment/redis -n phishing-detection -- \
  redis-cli -a "$REDIS_PASSWORD" FLUSHALL

# Clear specific database
kubectl exec -it deployment/redis -n phishing-detection -- \
  redis-cli -a "$REDIS_PASSWORD" FLUSHDB

# Clear specific keys
kubectl exec -it deployment/redis -n phishing-detection -- \
  redis-cli -a "$REDIS_PASSWORD" DEL "domain:example.com"
```

### Check Cache Statistics

```bash
# Get cache info
kubectl exec -it deployment/redis -n phishing-detection -- \
  redis-cli -a "$REDIS_PASSWORD" INFO stats

# Get memory usage
kubectl exec -it deployment/redis -n phishing-detection -- \
  redis-cli -a "$REDIS_PASSWORD" INFO memory

# Get keyspace info
kubectl exec -it deployment/redis -n phishing-detection -- \
  redis-cli -a "$REDIS_PASSWORD" INFO keyspace
```

### Monitor Cache Hit Rate

```bash
# Get hit/miss stats
kubectl exec -it deployment/redis -n phishing-detection -- \
  redis-cli -a "$REDIS_PASSWORD" INFO stats | grep keyspace

# Calculate hit rate
# hit_rate = hits / (hits + misses)
```

### Warm Cache

```bash
# Run cache warming script
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  python scripts/warm_cache.py

# Or manually warm specific domains
kubectl exec -it deployment/redis -n phishing-detection -- \
  redis-cli -a "$REDIS_PASSWORD" SET "domain:google.com" '{"reputation": 100}'
```

### Adjust Cache TTL

```bash
# Update ConfigMap with new TTL
kubectl patch configmap phishing-api-config -n phishing-detection \
  --type merge -p '{"data":{"CACHE_TTL_SECONDS":"7200"}}'

# Restart API to pick up changes
kubectl rollout restart deployment/phishing-api -n phishing-detection
```

---

## Log Management

### View Logs

```bash
# View API logs
kubectl logs -f deployment/phishing-api -n phishing-detection

# View logs from all replicas
kubectl logs -f deployment/phishing-api -n phishing-detection --all-containers=true

# View logs from specific pod
kubectl logs -f <pod-name> -n phishing-detection

# View previous container logs (if crashed)
kubectl logs <pod-name> -n phishing-detection --previous
```

### Search Logs

```bash
# Search for errors
kubectl logs deployment/phishing-api -n phishing-detection | grep ERROR

# Search for specific request
kubectl logs deployment/phishing-api -n phishing-detection | grep "request_id=abc123"

# Search with context
kubectl logs deployment/phishing-api -n phishing-detection | grep -A 5 -B 5 "error"
```

### Export Logs

```bash
# Export to file
kubectl logs deployment/phishing-api -n phishing-detection > api-logs.txt

# Export with timestamp
kubectl logs deployment/phishing-api -n phishing-detection \
  --timestamps > api-logs-$(date +%Y%m%d).txt

# Export from all pods
for pod in $(kubectl get pods -l app=phishing-api -n phishing-detection -o name); do
  kubectl logs $pod -n phishing-detection > ${pod}-logs.txt
done
```

### Log Rotation

```bash
# Check log volume usage
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  df -h /var/log

# Clean old logs (if using file logging)
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  find /var/log -name "*.log" -mtime +7 -delete
```

### Kibana Log Analysis

```bash
# Port-forward to Kibana
kubectl port-forward -n phishing-detection svc/kibana 5601:5601

# Access Kibana at http://localhost:5601

# Create index pattern: filebeat-*
# Search logs with KQL:
# - app: "phishing-api"
# - level: "ERROR"
# - timestamp: last 24 hours
```

---

## Common Troubleshooting

### High CPU Usage

**Diagnosis:**
```bash
# Check CPU usage
kubectl top pods -n phishing-detection

# Check which pods are using most CPU
kubectl top pods -n phishing-detection --sort-by=cpu
```

**Resolution:**
```bash
# Scale horizontally
kubectl scale deployment phishing-api --replicas=5 -n phishing-detection

# Or increase CPU limits
kubectl set resources deployment phishing-api -n phishing-detection \
  --limits=cpu=4000m
```

### High Memory Usage

**Diagnosis:**
```bash
# Check memory usage
kubectl top pods -n phishing-detection

# Check for memory leaks
kubectl logs deployment/phishing-api -n phishing-detection | grep "memory"
```

**Resolution:**
```bash
# Increase memory limits
kubectl set resources deployment phishing-api -n phishing-detection \
  --limits=memory=8Gi

# Restart to clear memory
kubectl rollout restart deployment/phishing-api -n phishing-detection
```

### Slow Response Times

**Diagnosis:**
```bash
# Check response times in Grafana
kubectl port-forward -n monitoring svc/prometheus-grafana 3000:80

# Check database slow queries
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  mongosh -u admin -p "$MONGODB_PASSWORD" --authenticationDatabase admin \
  --eval "db.currentOp()"

# Check cache hit rate
kubectl exec -it deployment/redis -n phishing-detection -- \
  redis-cli -a "$REDIS_PASSWORD" INFO stats
```

**Resolution:**
```bash
# Scale API
kubectl scale deployment phishing-api --replicas=5 -n phishing-detection

# Warm cache
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  python scripts/warm_cache.py

# Optimize database indexes
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  mongosh -u admin -p "$MONGODB_PASSWORD" --authenticationDatabase admin \
  --eval "db.getSiblingDB('phishing_detection').url_analyses.getIndexes()"
```

### Connection Errors

**Diagnosis:**
```bash
# Test database connection
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  curl http://mongodb:27017

# Test cache connection
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  curl http://redis:6379

# Check network policies
kubectl get networkpolicy -n phishing-detection
```

**Resolution:**
```bash
# Restart services
kubectl rollout restart deployment/mongodb -n phishing-detection
kubectl rollout restart deployment/redis -n phishing-detection
kubectl rollout restart deployment/phishing-api -n phishing-detection

# Check service endpoints
kubectl get endpoints -n phishing-detection
```

### Disk Space Issues

**Diagnosis:**
```bash
# Check PVC usage
kubectl exec -it deployment/mongodb -n phishing-detection -- df -h

# Check node disk space
kubectl describe node <node-name> | grep -A 5 "Allocated resources"
```

**Resolution:**
```bash
# Clean old data
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  mongosh -u admin -p "$MONGODB_PASSWORD" --authenticationDatabase admin \
  --eval "db.getSiblingDB('phishing_detection').url_analyses.deleteMany({timestamp: {\$lt: new Date(Date.now() - 90*24*60*60*1000)}})"

# Expand PVC
kubectl patch pvc mongodb-data-pvc -n phishing-detection \
  -p '{"spec":{"resources":{"requests":{"storage":"100Gi"}}}}'

# Clean old backups
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  find /backup -name "mongodb_backup_*" -mtime +30 -exec rm -rf {} \;
```

---

## Routine Maintenance Schedule

### Daily Tasks

- [ ] Check pod status
- [ ] Review error logs
- [ ] Monitor response times
- [ ] Check cache hit rate
- [ ] Verify backups completed

### Weekly Tasks

- [ ] Review resource usage trends
- [ ] Check database size
- [ ] Clean old logs
- [ ] Review alerts
- [ ] Update documentation

### Monthly Tasks

- [ ] Database maintenance (compact, reindex)
- [ ] Clean old data (>90 days)
- [ ] Review and optimize queries
- [ ] Security updates
- [ ] Performance review

### Quarterly Tasks

- [ ] Capacity planning review
- [ ] Disaster recovery drill
- [ ] Security audit
- [ ] Update runbooks
- [ ] Review SLAs

---

## Quick Reference Commands

```bash
# View all resources
kubectl get all -n phishing-detection

# Check pod status
kubectl get pods -n phishing-detection

# View logs
kubectl logs -f deployment/phishing-api -n phishing-detection

# Restart API
kubectl rollout restart deployment/phishing-api -n phishing-detection

# Scale API
kubectl scale deployment phishing-api --replicas=5 -n phishing-detection

# Check resource usage
kubectl top pods -n phishing-detection

# Port-forward to API
kubectl port-forward svc/phishing-api-service 8000:8000 -n phishing-detection

# Execute command in pod
kubectl exec -it deployment/phishing-api -n phishing-detection -- bash

# View events
kubectl get events -n phishing-detection --sort-by='.lastTimestamp'
```

---

## Support Contacts

- **On-Call Engineer**: [PagerDuty rotation]
- **Engineering Team**: #phishing-detection-eng
- **Platform Team**: #platform-support
- **Database Team**: #database-support

## References

- [Deployment Runbook](DEPLOYMENT_RUNBOOK.md)
- [Incident Response Runbook](INCIDENT_RESPONSE_RUNBOOK.md)
- [Maintenance Runbook](MAINTENANCE_RUNBOOK.md)
- [Monitoring and Alerting](../MONITORING_AND_ALERTING.md)

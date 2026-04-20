# Maintenance Runbook

## Overview

This runbook provides procedures for scheduled maintenance tasks for the Phishing Detection System. Follow these procedures to maintain system health, performance, and reliability.

## Table of Contents

1. [Planned Downtime Procedures](#planned-downtime-procedures)
2. [Database Maintenance](#database-maintenance)
3. [Log Rotation and Cleanup](#log-rotation-and-cleanup)
4. [Certificate Renewal](#certificate-renewal)
5. [Dependency Updates](#dependency-updates)
6. [Model Retraining Procedures](#model-retraining-procedures)

---

## Planned Downtime Procedures

### Pre-Maintenance Checklist

- [ ] Schedule maintenance window (off-peak hours)
- [ ] Notify stakeholders 48 hours in advance
- [ ] Update status page with maintenance notice
- [ ] Create backup of all data
- [ ] Prepare rollback plan
- [ ] Test procedures in staging environment
- [ ] Assign roles and responsibilities

### Maintenance Window Communication

**48 Hours Before:**
```
[SCHEDULED MAINTENANCE] Phishing Detection System

Date: YYYY-MM-DD
Time: HH:MM - HH:MM UTC (X hours)
Impact: API will be unavailable during this window

Reason: [Database upgrade / Security patches / Performance optimization]

We apologize for any inconvenience.
```

**24 Hours Before:**
```
[REMINDER] Scheduled maintenance in 24 hours

The Phishing Detection System will undergo scheduled maintenance tomorrow.

Date: YYYY-MM-DD
Time: HH:MM - HH:MM UTC (X hours)

Please plan accordingly.
```

**Start of Maintenance:**
```
[MAINTENANCE IN PROGRESS] Phishing Detection System

Maintenance has started and is expected to complete by HH:MM UTC.

Status updates will be provided every 30 minutes.
```

### Maintenance Procedure

#### Step 1: Enable Maintenance Mode

```bash
# Update status page
# Set maintenance mode flag

# Scale down API to 0 (graceful shutdown)
kubectl scale deployment phishing-api --replicas=0 -n phishing-detection

# Wait for all connections to drain
sleep 30

# Verify no pods running
kubectl get pods -l app=phishing-api -n phishing-detection
```

#### Step 2: Create Pre-Maintenance Backup

```bash
# Backup MongoDB
kubectl create job --from=cronjob/mongodb-backup \
  mongodb-backup-pre-maintenance-$(date +%Y%m%d) -n phishing-detection

# Wait for backup to complete
kubectl wait --for=condition=complete \
  job/mongodb-backup-pre-maintenance-$(date +%Y%m%d) \
  -n phishing-detection --timeout=600s

# Verify backup
kubectl logs job/mongodb-backup-pre-maintenance-$(date +%Y%m%d) -n phishing-detection

# Backup Redis (if needed)
kubectl exec -it deployment/redis -n phishing-detection -- \
  redis-cli -a "$REDIS_PASSWORD" SAVE
```

#### Step 3: Perform Maintenance Tasks

```bash
# Execute maintenance tasks (see specific sections below)
# - Database maintenance
# - Dependency updates
# - Configuration changes
# - etc.
```

#### Step 4: Verify System Health

```bash
# Start API with 1 replica for testing
kubectl scale deployment phishing-api --replicas=1 -n phishing-detection

# Wait for pod to be ready
kubectl wait --for=condition=ready pod -l app=phishing-api \
  -n phishing-detection --timeout=300s

# Test health endpoint
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  curl http://localhost:8000/api/v1/health

# Test API endpoints
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  curl -X POST http://localhost:8000/api/v1/analyze/url \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com"}'

# Check logs for errors
kubectl logs deployment/phishing-api -n phishing-detection | grep ERROR
```

#### Step 5: Resume Normal Operations

```bash
# Scale API to normal replica count
kubectl scale deployment phishing-api --replicas=3 -n phishing-detection

# Verify all pods are running
kubectl get pods -l app=phishing-api -n phishing-detection

# Monitor for 15 minutes
kubectl logs -f deployment/phishing-api -n phishing-detection

# Check metrics
kubectl port-forward -n monitoring svc/prometheus-grafana 3000:80
```

#### Step 6: Complete Maintenance

```bash
# Update status page
# Disable maintenance mode
# Notify stakeholders
```

**Completion Communication:**
```
[MAINTENANCE COMPLETE] Phishing Detection System

Scheduled maintenance has been completed successfully.

All systems are now operating normally.

Thank you for your patience.
```

### Rollback Procedure

If issues are detected during maintenance:

```bash
# Stop API
kubectl scale deployment phishing-api --replicas=0 -n phishing-detection

# Restore from pre-maintenance backup
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  mongorestore \
    --host=localhost \
    --port=27017 \
    --username=admin \
    --password="$MONGODB_PASSWORD" \
    --authenticationDatabase=admin \
    --db=phishing_detection \
    --drop \
    /backup/mongodb_backup_pre_maintenance_YYYYMMDD/phishing_detection

# Rollback deployment
kubectl rollout undo deployment/phishing-api -n phishing-detection

# Scale up API
kubectl scale deployment phishing-api --replicas=3 -n phishing-detection

# Verify system is working
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  curl http://localhost:8000/api/v1/health

# Notify stakeholders of rollback
```

---

## Database Maintenance

### Monthly Database Maintenance

**Schedule**: First Sunday of each month, 2:00 AM UTC

#### Task 1: Compact Collections

```bash
# Connect to MongoDB
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  mongosh -u admin -p "$MONGODB_PASSWORD" --authenticationDatabase admin

# Compact collections
use phishing_detection

db.runCommand({compact: 'url_analyses'})
db.runCommand({compact: 'email_analyses'})
db.runCommand({compact: 'threat_intelligence'})
db.runCommand({compact: 'user_feedback'})
db.runCommand({compact: 'domain_reputation'})

# Check collection sizes after compaction
db.stats(1024*1024)
```

#### Task 2: Rebuild Indexes

```bash
# Rebuild indexes for better performance
use phishing_detection

db.url_analyses.reIndex()
db.email_analyses.reIndex()
db.threat_intelligence.reIndex()
db.user_feedback.reIndex()
db.domain_reputation.reIndex()

# Verify indexes
db.url_analyses.getIndexes()
```

#### Task 3: Analyze Query Performance

```bash
# Enable profiling
db.setProfilingLevel(2)

# Wait 1 hour to collect data

# Analyze slow queries
db.system.profile.find({millis: {$gt: 100}}).sort({ts: -1}).limit(10)

# Disable profiling
db.setProfilingLevel(0)
```

#### Task 4: Clean Old Data

```bash
# Delete URL analyses older than 90 days
use phishing_detection

db.url_analyses.deleteMany({
  timestamp: { $lt: new Date(Date.now() - 90*24*60*60*1000) }
})

# Delete email analyses older than 90 days
db.email_analyses.deleteMany({
  timestamp: { $lt: new Date(Date.now() - 90*24*60*60*1000) }
})

# Delete old threat intelligence (older than 180 days and not verified)
db.threat_intelligence.deleteMany({
  last_updated: { $lt: new Date(Date.now() - 180*24*60*60*1000) },
  verified: false
})

# Check space reclaimed
db.stats(1024*1024)
```

#### Task 5: Verify Data Integrity

```bash
# Check for orphaned documents
use phishing_detection

# Count documents in each collection
db.url_analyses.count()
db.email_analyses.count()
db.threat_intelligence.count()
db.user_feedback.count()
db.domain_reputation.count()

# Check for null values in required fields
db.url_analyses.find({url: null}).count()
db.email_analyses.find({sender: null}).count()

# Verify indexes are being used
db.url_analyses.find({url: "https://example.com"}).explain("executionStats")
```

### Quarterly Database Maintenance

**Schedule**: First Sunday of January, April, July, October, 2:00 AM UTC

#### Task 1: Full Database Backup

```bash
# Create full backup
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  mongodump \
    --host=localhost \
    --port=27017 \
    --username=admin \
    --password="$MONGODB_PASSWORD" \
    --authenticationDatabase=admin \
    --out=/backup/quarterly_backup_$(date +%Y%m%d)

# Verify backup
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  ls -lh /backup/quarterly_backup_$(date +%Y%m%d)

# Copy backup to external storage
kubectl cp phishing-detection/mongodb-xxxxx:/backup/quarterly_backup_$(date +%Y%m%d) \
  ./quarterly_backup_$(date +%Y%m%d)

# Upload to S3 (or other cloud storage)
aws s3 cp ./quarterly_backup_$(date +%Y%m%d) \
  s3://phishing-detection-backups/quarterly/
```

#### Task 2: Database Statistics Review

```bash
# Generate database statistics report
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  mongosh -u admin -p "$MONGODB_PASSWORD" --authenticationDatabase admin <<EOF
use phishing_detection

print("=== Database Statistics ===")
print("Database Size:", db.stats(1024*1024).dataSize, "MB")
print("Index Size:", db.stats(1024*1024).indexSize, "MB")
print("Total Size:", db.stats(1024*1024).storageSize, "MB")

print("\n=== Collection Counts ===")
print("URL Analyses:", db.url_analyses.count())
print("Email Analyses:", db.email_analyses.count())
print("Threat Intelligence:", db.threat_intelligence.count())
print("User Feedback:", db.user_feedback.count())
print("Domain Reputation:", db.domain_reputation.count())

print("\n=== Growth Rate ===")
// Calculate growth rate over last quarter
EOF
```

---

## Log Rotation and Cleanup

### Daily Log Rotation

**Schedule**: Daily at 1:00 AM UTC (automated via logrotate)

#### Verify Log Rotation

```bash
# Check log rotation configuration
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  cat /etc/logrotate.d/phishing-api

# Manually trigger log rotation (if needed)
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  logrotate -f /etc/logrotate.conf
```

### Weekly Log Cleanup

**Schedule**: Every Sunday at 3:00 AM UTC

#### Clean Old Logs

```bash
# Clean logs older than 7 days
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  find /var/log -name "*.log" -mtime +7 -delete

# Clean compressed logs older than 30 days
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  find /var/log -name "*.log.gz" -mtime +30 -delete

# Verify disk space
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  df -h /var/log
```

### Elasticsearch Log Cleanup

**Schedule**: Daily at 2:00 AM UTC

#### Clean Old Elasticsearch Indices

```bash
# List indices
kubectl exec -it deployment/elasticsearch -n phishing-detection -- \
  curl -X GET "localhost:9200/_cat/indices?v"

# Delete indices older than 30 days
kubectl exec -it deployment/elasticsearch -n phishing-detection -- \
  curl -X DELETE "localhost:9200/filebeat-$(date -d '30 days ago' +%Y.%m.%d)"

# Verify deletion
kubectl exec -it deployment/elasticsearch -n phishing-detection -- \
  curl -X GET "localhost:9200/_cat/indices?v"
```

---

## Certificate Renewal

### TLS Certificate Renewal

**Schedule**: 30 days before expiry (automated via cert-manager)

#### Check Certificate Expiry

```bash
# Check certificate expiry date
kubectl get certificate -n phishing-detection

# Get detailed certificate info
kubectl describe certificate phishing-api-tls -n phishing-detection

# Check expiry date from secret
kubectl get secret phishing-api-tls -n phishing-detection \
  -o jsonpath='{.data.tls\.crt}' | base64 -d | openssl x509 -noout -dates
```

#### Manual Certificate Renewal

```bash
# Delete certificate (cert-manager will recreate)
kubectl delete certificate phishing-api-tls -n phishing-detection

# Wait for renewal
kubectl get certificate -n phishing-detection -w

# Verify new certificate
kubectl describe certificate phishing-api-tls -n phishing-detection

# Check new expiry date
kubectl get secret phishing-api-tls -n phishing-detection \
  -o jsonpath='{.data.tls\.crt}' | base64 -d | openssl x509 -noout -dates
```

### API Key Rotation

**Schedule**: Every 90 days

#### Rotate API Keys

```bash
# Generate new API keys
# - Gemini API: https://makersuite.google.com/app/apikey
# - MISP API: https://your-misp-instance.com/users/view/me
# - OTX API: https://otx.alienvault.com/api

# Update secrets
kubectl create secret generic phishing-api-secrets \
  --from-literal=GEMINI_API_KEY="new-gemini-key" \
  --from-literal=MISP_API_KEY="new-misp-key" \
  --from-literal=OTX_API_KEY="new-otx-key" \
  --dry-run=client -o yaml | kubectl apply -f -

# Rolling restart to pick up new keys
kubectl rollout restart deployment/phishing-api -n phishing-detection

# Verify API is working with new keys
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  curl http://localhost:8000/api/v1/health

# Revoke old API keys
```

---

## Dependency Updates

### Monthly Security Updates

**Schedule**: Second Tuesday of each month (Patch Tuesday + 1 week)

#### Update Base Images

```bash
# Update Dockerfile with new base image
cd phishing-detection-system

# Update Python base image
sed -i 's/python:3.11-slim/python:3.11.X-slim/' Dockerfile.prod

# Rebuild image
docker build -t phishing-detection-api:v1.X.X -f Dockerfile.prod .

# Push to registry
docker tag phishing-detection-api:v1.X.X your-registry/phishing-detection-api:v1.X.X
docker push your-registry/phishing-detection-api:v1.X.X

# Update deployment
kubectl set image deployment/phishing-api \
  api=your-registry/phishing-detection-api:v1.X.X \
  -n phishing-detection

# Monitor rollout
kubectl rollout status deployment/phishing-api -n phishing-detection
```

#### Update Python Dependencies

```bash
# Update requirements.txt
pip list --outdated
pip install --upgrade <package>

# Update requirements.txt
pip freeze > requirements.txt

# Test locally
docker build -t phishing-detection-api:test -f Dockerfile.prod .
docker run --rm phishing-detection-api:test pytest

# Deploy to staging
# Test in staging
# Deploy to production
```

### Quarterly Major Updates

**Schedule**: First month of each quarter

#### Update Kubernetes Components

```bash
# Update kubectl
curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
chmod +x kubectl
sudo mv kubectl /usr/local/bin/

# Update Helm
curl https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash

# Update Kubernetes cluster (follow cloud provider instructions)
# - AWS EKS: eksctl upgrade cluster
# - GKE: gcloud container clusters upgrade
# - AKS: az aks upgrade
```

---

## Model Retraining Procedures

### Weekly Model Retraining

**Schedule**: Every Sunday at 4:00 AM UTC

#### Retrain NLP Model

```bash
# Collect user feedback from last week
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  python scripts/collect_feedback.py --days=7

# Prepare training data
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  python scripts/prepare_training_data.py

# Train model
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  python scripts/train_nlp_model.py

# Evaluate model
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  python scripts/evaluate_model.py

# Deploy model (if performance improved)
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  python scripts/deploy_model.py --version=v1.X.X
```

### Monthly Visual Model Retraining

**Schedule**: First Sunday of each month at 5:00 AM UTC

#### Retrain CNN Model

```bash
# Collect new phishing screenshots
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  python scripts/collect_screenshots.py --days=30

# Prepare training data
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  python scripts/prepare_visual_training_data.py

# Train CNN model
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  python scripts/train_cnn_model.py

# Evaluate model
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  python scripts/evaluate_visual_model.py

# Deploy model (if performance improved)
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  python scripts/deploy_visual_model.py --version=v1.X.X
```

---

## Maintenance Checklist

### Daily

- [ ] Check system health
- [ ] Review error logs
- [ ] Monitor response times
- [ ] Verify backups completed
- [ ] Check disk space

### Weekly

- [ ] Review metrics and trends
- [ ] Clean old logs
- [ ] Retrain NLP model
- [ ] Review alerts
- [ ] Update documentation

### Monthly

- [ ] Database maintenance
- [ ] Security updates
- [ ] Retrain visual model
- [ ] Review capacity
- [ ] Performance optimization

### Quarterly

- [ ] Full database backup
- [ ] Major dependency updates
- [ ] Security audit
- [ ] Disaster recovery drill
- [ ] Review and update runbooks

---

## Support Contacts

- **On-Call Engineer**: [PagerDuty rotation]
- **Engineering Team**: #phishing-detection-eng
- **Platform Team**: #platform-support
- **Database Team**: #database-support

## References

- [Deployment Runbook](DEPLOYMENT_RUNBOOK.md)
- [Operations Runbook](OPERATIONS_RUNBOOK.md)
- [Disaster Recovery](DISASTER_RECOVERY.md)

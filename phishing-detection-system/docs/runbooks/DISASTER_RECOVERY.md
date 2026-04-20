# Disaster Recovery Documentation

## Overview

This document outlines disaster recovery procedures for the Phishing Detection System. These procedures ensure business continuity in the event of catastrophic failures, data loss, or infrastructure outages.

## Table of Contents

1. [Backup Strategies](#backup-strategies)
2. [Recovery Procedures](#recovery-procedures)
3. [RTO/RPO Targets](#rtorpo-targets)
4. [Failover Procedures](#failover-procedures)
5. [Disaster Recovery Testing](#disaster-recovery-testing)

---

## Backup Strategies

### Backup Types

#### 1. Database Backups

**Automated Daily Backups**:
- **Schedule**: Daily at 2:00 AM UTC
- **Retention**: 30 days
- **Location**: Kubernetes PVC + S3
- **Type**: Full MongoDB dump

```bash
# Verify daily backup
kubectl get cronjob mongodb-backup -n phishing-detection

# Check recent backups
kubectl get jobs -n phishing-detection | grep backup

# List backup files
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  ls -lh /backup
```

**Weekly Full Backups**:
- **Schedule**: Every Sunday at 2:00 AM UTC
- **Retention**: 12 weeks
- **Location**: S3 with versioning
- **Type**: Full MongoDB dump with compression

**Monthly Archive Backups**:
- **Schedule**: First Sunday of each month
- **Retention**: 12 months
- **Location**: S3 Glacier
- **Type**: Full MongoDB dump with compression

#### 2. Configuration Backups

**Kubernetes Manifests**:
```bash
# Backup all Kubernetes resources
kubectl get all -n phishing-detection -o yaml > k8s-backup-$(date +%Y%m%d).yaml

# Backup ConfigMaps
kubectl get configmap -n phishing-detection -o yaml > configmaps-$(date +%Y%m%d).yaml

# Backup Secrets (encrypted)
kubectl get secrets -n phishing-detection -o yaml > secrets-$(date +%Y%m%d).yaml

# Store in version control (secrets encrypted)
git add k8s-backup-$(date +%Y%m%d).yaml
git commit -m "Backup: $(date +%Y%m%d)"
git push
```

#### 3. Application Code Backups

**Git Repository**:
- **Location**: GitHub with redundant mirrors
- **Retention**: Indefinite
- **Backup**: Automated via GitHub

**Docker Images**:
- **Location**: Docker registry with replication
- **Retention**: Last 10 versions
- **Backup**: Automated via CI/CD

### Backup Verification

#### Daily Verification

```bash
# Verify backup completed successfully
kubectl logs job/mongodb-backup-$(date +%Y%m%d) -n phishing-detection

# Check backup size
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  du -sh /backup/mongodb_backup_$(date +%Y%m%d)*

# Verify backup integrity
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  mongorestore --dryRun \
    /backup/mongodb_backup_$(date +%Y%m%d)*/phishing_detection
```

#### Weekly Verification

```bash
# Restore backup to test environment
kubectl create namespace phishing-detection-test

# Deploy test MongoDB
kubectl apply -f k8s/mongodb-deployment.yaml -n phishing-detection-test

# Restore backup
kubectl exec -it deployment/mongodb -n phishing-detection-test -- \
  mongorestore \
    --host=localhost \
    --port=27017 \
    --username=admin \
    --password="$MONGODB_PASSWORD" \
    --authenticationDatabase=admin \
    --db=phishing_detection \
    /backup/mongodb_backup_$(date +%Y%m%d)*/phishing_detection

# Verify data
kubectl exec -it deployment/mongodb -n phishing-detection-test -- \
  mongosh -u admin -p "$MONGODB_PASSWORD" --authenticationDatabase admin \
  --eval "db.getSiblingDB('phishing_detection').url_analyses.count()"

# Cleanup test environment
kubectl delete namespace phishing-detection-test
```

### Backup Storage

#### Primary Storage: Kubernetes PVC

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: mongodb-backup-pvc
  namespace: phishing-detection
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 20Gi
  storageClassName: standard
```

#### Secondary Storage: AWS S3

```bash
# Configure S3 backup
aws s3 mb s3://phishing-detection-backups

# Enable versioning
aws s3api put-bucket-versioning \
  --bucket phishing-detection-backups \
  --versioning-configuration Status=Enabled

# Configure lifecycle policy
aws s3api put-bucket-lifecycle-configuration \
  --bucket phishing-detection-backups \
  --lifecycle-configuration file://s3-lifecycle.json
```

**S3 Lifecycle Policy** (`s3-lifecycle.json`):
```json
{
  "Rules": [
    {
      "Id": "MoveToGlacierAfter90Days",
      "Status": "Enabled",
      "Transitions": [
        {
          "Days": 90,
          "StorageClass": "GLACIER"
        }
      ],
      "NoncurrentVersionTransitions": [
        {
          "NoncurrentDays": 30,
          "StorageClass": "GLACIER"
        }
      ]
    },
    {
      "Id": "DeleteOldVersionsAfter365Days",
      "Status": "Enabled",
      "NoncurrentVersionExpiration": {
        "NoncurrentDays": 365
      }
    }
  ]
}
```

#### Automated S3 Sync

```bash
# Create CronJob for S3 sync
kubectl apply -f - <<EOF
apiVersion: batch/v1
kind: CronJob
metadata:
  name: backup-s3-sync
  namespace: phishing-detection
spec:
  schedule: "0 3 * * *"  # Daily at 3 AM UTC
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: s3-sync
            image: amazon/aws-cli:latest
            command:
            - /bin/sh
            - -c
            - |
              aws s3 sync /backup s3://phishing-detection-backups/mongodb/ \
                --exclude "*" \
                --include "mongodb_backup_*" \
                --storage-class STANDARD_IA
            volumeMounts:
            - name: backup-volume
              mountPath: /backup
            env:
            - name: AWS_ACCESS_KEY_ID
              valueFrom:
                secretKeyRef:
                  name: aws-credentials
                  key: access-key-id
            - name: AWS_SECRET_ACCESS_KEY
              valueFrom:
                secretKeyRef:
                  name: aws-credentials
                  key: secret-access-key
          volumes:
          - name: backup-volume
            persistentVolumeClaim:
              claimName: mongodb-backup-pvc
          restartPolicy: OnFailure
EOF
```

---

## Recovery Procedures

### Scenario 1: Complete Database Loss

**RTO**: 2 hours  
**RPO**: 24 hours (last daily backup)

#### Recovery Steps

1. **Assess Damage**
   ```bash
   # Check database status
   kubectl get pods -l app=mongodb -n phishing-detection
   kubectl logs deployment/mongodb -n phishing-detection
   
   # Check PVC status
   kubectl get pvc -n phishing-detection | grep mongodb
   ```

2. **Stop Application**
   ```bash
   # Scale down API to prevent connection attempts
   kubectl scale deployment phishing-api --replicas=0 -n phishing-detection
   ```

3. **Restore Database**
   ```bash
   # Delete corrupted PVC (if needed)
   kubectl delete pvc mongodb-data-pvc -n phishing-detection
   
   # Recreate PVC
   kubectl apply -f k8s/persistent-volumes.yaml
   
   # Restart MongoDB
   kubectl rollout restart deployment/mongodb -n phishing-detection
   
   # Wait for MongoDB to be ready
   kubectl wait --for=condition=ready pod -l app=mongodb \
     -n phishing-detection --timeout=300s
   ```

4. **Restore from Backup**
   ```bash
   # List available backups
   kubectl exec -it deployment/mongodb -n phishing-detection -- \
     ls -la /backup
   
   # Restore from most recent backup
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
   ```

5. **Verify Restore**
   ```bash
   # Check database statistics
   kubectl exec -it deployment/mongodb -n phishing-detection -- \
     mongosh -u admin -p "$MONGODB_PASSWORD" --authenticationDatabase admin \
     --eval "db.getSiblingDB('phishing_detection').stats()"
   
   # Verify data integrity
   kubectl exec -it deployment/mongodb -n phishing-detection -- \
     mongosh -u admin -p "$MONGODB_PASSWORD" --authenticationDatabase admin <<EOF
   use phishing_detection
   print("URL Analyses:", db.url_analyses.count())
   print("Email Analyses:", db.email_analyses.count())
   print("Threat Intelligence:", db.threat_intelligence.count())
   EOF
   ```

6. **Restart Application**
   ```bash
   # Scale up API
   kubectl scale deployment phishing-api --replicas=3 -n phishing-detection
   
   # Verify API is working
   kubectl exec -it deployment/phishing-api -n phishing-detection -- \
     curl http://localhost:8000/api/v1/health
   ```

7. **Verify Full Recovery**
   ```bash
   # Test API endpoints
   curl -X POST "https://api.yourdomain.com/api/v1/analyze/url" \
     -H "Content-Type: application/json" \
     -H "Authorization: Bearer YOUR_API_KEY" \
     -d '{"url": "https://example.com"}'
   
   # Check metrics
   kubectl port-forward -n monitoring svc/prometheus-grafana 3000:80
   ```

**Estimated Recovery Time**: 1-2 hours

---

### Scenario 2: Complete Cluster Failure

**RTO**: 4 hours  
**RPO**: 24 hours

#### Recovery Steps

1. **Provision New Cluster**
   ```bash
   # AWS EKS
   eksctl create cluster \
     --name phishing-detection-dr \
     --region us-east-1 \
     --nodegroup-name standard-workers \
     --node-type t3.large \
     --nodes 3 \
     --nodes-min 3 \
     --nodes-max 10
   
   # Or GKE
   gcloud container clusters create phishing-detection-dr \
     --zone us-central1-a \
     --num-nodes 3 \
     --machine-type n1-standard-4
   ```

2. **Restore Configuration**
   ```bash
   # Clone repository
   git clone https://github.com/your-org/phishing-detection-system.git
   cd phishing-detection-system
   
   # Apply Kubernetes manifests
   kubectl apply -f k8s/namespace.yaml
   kubectl apply -f k8s/configmap.yaml
   kubectl apply -f k8s/secrets.yaml
   kubectl apply -f k8s/persistent-volumes.yaml
   ```

3. **Deploy Infrastructure**
   ```bash
   # Deploy MongoDB
   kubectl apply -f k8s/mongodb-deployment.yaml
   kubectl wait --for=condition=ready pod -l app=mongodb \
     -n phishing-detection --timeout=300s
   
   # Deploy Redis
   kubectl apply -f k8s/redis-deployment.yaml
   kubectl wait --for=condition=ready pod -l app=redis \
     -n phishing-detection --timeout=300s
   ```

4. **Restore Database from S3**
   ```bash
   # Download backup from S3
   aws s3 cp s3://phishing-detection-backups/mongodb/mongodb_backup_latest.tar.gz \
     /tmp/mongodb_backup.tar.gz
   
   # Copy to MongoDB pod
   kubectl cp /tmp/mongodb_backup.tar.gz \
     phishing-detection/mongodb-xxxxx:/tmp/mongodb_backup.tar.gz
   
   # Extract and restore
   kubectl exec -it deployment/mongodb -n phishing-detection -- bash <<EOF
   cd /tmp
   tar -xzf mongodb_backup.tar.gz
   mongorestore \
     --host=localhost \
     --port=27017 \
     --username=admin \
     --password="$MONGODB_PASSWORD" \
     --authenticationDatabase=admin \
     --db=phishing_detection \
     --drop \
     /tmp/mongodb_backup/phishing_detection
   EOF
   ```

5. **Deploy Application**
   ```bash
   # Deploy API
   kubectl apply -f k8s/api-deployment.yaml
   kubectl apply -f k8s/hpa.yaml
   kubectl apply -f k8s/ingress.yaml
   kubectl apply -f k8s/network-policy.yaml
   
   # Wait for API to be ready
   kubectl wait --for=condition=ready pod -l app=phishing-api \
     -n phishing-detection --timeout=300s
   ```

6. **Deploy Monitoring**
   ```bash
   # Deploy ELK stack
   ./k8s/deploy-elk-stack.sh
   
   # Deploy Prometheus/Grafana
   kubectl apply -f k8s/service-monitor.yaml
   ```

7. **Update DNS**
   ```bash
   # Get new ingress IP
   INGRESS_IP=$(kubectl get ingress phishing-api-ingress -n phishing-detection \
     -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
   
   # Update DNS A record
   # api.yourdomain.com -> $INGRESS_IP
   ```

8. **Verify Full Recovery**
   ```bash
   # Test all endpoints
   curl https://api.yourdomain.com/api/v1/health
   
   # Check metrics
   # Check logs
   # Verify data integrity
   ```

**Estimated Recovery Time**: 3-4 hours

---

### Scenario 3: Region-Wide Outage

**RTO**: 6 hours  
**RPO**: 24 hours

#### Recovery Steps

1. **Activate DR Region**
   ```bash
   # Switch to DR region
   export AWS_REGION=us-west-2
   kubectl config use-context dr-cluster
   ```

2. **Follow Cluster Recovery Procedure**
   - See Scenario 2: Complete Cluster Failure
   - Use backups from S3 (replicated to DR region)

3. **Update Global DNS**
   ```bash
   # Update Route53 (or equivalent)
   aws route53 change-resource-record-sets \
     --hosted-zone-id ZXXXXXXXXXXXXX \
     --change-batch file://dns-failover.json
   ```

**DNS Failover Configuration** (`dns-failover.json`):
```json
{
  "Changes": [
    {
      "Action": "UPSERT",
      "ResourceRecordSet": {
        "Name": "api.yourdomain.com",
        "Type": "A",
        "SetIdentifier": "DR-Region",
        "Failover": "PRIMARY",
        "TTL": 60,
        "ResourceRecords": [
          {
            "Value": "DR_INGRESS_IP"
          }
        ]
      }
    }
  ]
}
```

**Estimated Recovery Time**: 5-6 hours

---

## RTO/RPO Targets

### Recovery Time Objective (RTO)

| Scenario | RTO Target | Maximum Acceptable Downtime |
|----------|------------|----------------------------|
| Single Pod Failure | 1 minute | 5 minutes |
| Database Failure | 2 hours | 4 hours |
| Complete Cluster Failure | 4 hours | 8 hours |
| Region-Wide Outage | 6 hours | 12 hours |
| Catastrophic Failure | 24 hours | 48 hours |

### Recovery Point Objective (RPO)

| Data Type | RPO Target | Maximum Acceptable Data Loss |
|-----------|------------|------------------------------|
| URL Analyses | 24 hours | 48 hours |
| Email Analyses | 24 hours | 48 hours |
| Threat Intelligence | 6 hours | 24 hours |
| User Feedback | 24 hours | 48 hours |
| Configuration | 0 hours | 1 hour |

### SLA Commitments

- **Availability**: 99.9% uptime (8.76 hours downtime per year)
- **Data Durability**: 99.999999999% (11 nines)
- **Backup Success Rate**: 99.9%
- **Recovery Success Rate**: 99%

---

## Failover Procedures

### Automatic Failover

#### Pod-Level Failover

**Kubernetes handles automatically**:
- Pod crashes → Kubernetes restarts pod
- Node failure → Kubernetes reschedules pods
- Health check failures → Kubernetes replaces pod

**No manual intervention required**

#### Database Failover

**MongoDB Replica Set** (if configured):
```bash
# Check replica set status
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  mongosh -u admin -p "$MONGODB_PASSWORD" --authenticationDatabase admin \
  --eval "rs.status()"

# Automatic failover occurs when primary fails
# Secondary is automatically promoted to primary
```

### Manual Failover

#### Failover to DR Cluster

1. **Verify DR Cluster Ready**
   ```bash
   kubectl config use-context dr-cluster
   kubectl get pods -n phishing-detection
   ```

2. **Update DNS to Point to DR**
   ```bash
   # Update DNS records
   # Wait for DNS propagation (5-30 minutes)
   ```

3. **Verify Traffic Routing to DR**
   ```bash
   # Test API endpoint
   curl https://api.yourdomain.com/api/v1/health
   
   # Check access logs
   kubectl logs -f deployment/phishing-api -n phishing-detection
   ```

4. **Monitor DR Cluster**
   ```bash
   # Watch metrics
   # Check for errors
   # Verify performance
   ```

#### Failback to Primary

1. **Restore Primary Cluster**
   - Follow recovery procedures
   - Verify all services healthy

2. **Sync Data from DR to Primary**
   ```bash
   # Export data from DR
   kubectl exec -it deployment/mongodb -n phishing-detection -- \
     mongodump --out=/tmp/dr-export
   
   # Import to primary
   kubectl exec -it deployment/mongodb -n phishing-detection -- \
     mongorestore /tmp/dr-export
   ```

3. **Update DNS to Point to Primary**
   ```bash
   # Update DNS records
   # Wait for DNS propagation
   ```

4. **Deactivate DR Cluster**
   ```bash
   # Scale down DR cluster (keep running for quick failover)
   kubectl scale deployment phishing-api --replicas=1 -n phishing-detection
   ```

---

## Disaster Recovery Testing

### Quarterly DR Drill

**Schedule**: First Saturday of January, April, July, October

#### DR Drill Procedure

1. **Pre-Drill Preparation**
   - [ ] Schedule drill date and time
   - [ ] Notify all stakeholders
   - [ ] Prepare test plan
   - [ ] Assign roles and responsibilities
   - [ ] Set up monitoring and logging

2. **Drill Execution**
   ```bash
   # Simulate disaster (in test environment)
   kubectl delete namespace phishing-detection-test
   
   # Start timer
   START_TIME=$(date +%s)
   
   # Execute recovery procedures
   # (Follow recovery procedures for specific scenario)
   
   # Stop timer
   END_TIME=$(date +%s)
   RECOVERY_TIME=$((END_TIME - START_TIME))
   
   echo "Recovery completed in $RECOVERY_TIME seconds"
   ```

3. **Verification**
   - [ ] All services running
   - [ ] Data integrity verified
   - [ ] API endpoints responding
   - [ ] Monitoring working
   - [ ] Logs being collected

4. **Post-Drill Review**
   - Document recovery time
   - Identify issues encountered
   - Update procedures
   - Create action items
   - Schedule follow-up

#### DR Drill Checklist

- [ ] Backup restoration successful
- [ ] Database recovery successful
- [ ] Application deployment successful
- [ ] Monitoring deployment successful
- [ ] DNS failover successful
- [ ] API endpoints accessible
- [ ] Data integrity verified
- [ ] Performance acceptable
- [ ] RTO target met
- [ ] RPO target met

---

## Disaster Recovery Contacts

### Emergency Contacts

**Incident Commander**:
- Name: [Name]
- Phone: [Phone]
- Email: [Email]

**Technical Lead**:
- Name: [Name]
- Phone: [Phone]
- Email: [Email]

**Database Administrator**:
- Name: [Name]
- Phone: [Phone]
- Email: [Email]

**Platform Engineer**:
- Name: [Name]
- Phone: [Phone]
- Email: [Email]

### Vendor Contacts

**AWS Support**:
- Phone: 1-800-XXX-XXXX
- Support Portal: https://console.aws.amazon.com/support/

**MongoDB Support**:
- Phone: 1-866-XXX-XXXX
- Support Portal: https://support.mongodb.com/

**Google Cloud Support** (for Gemini API):
- Phone: 1-877-XXX-XXXX
- Support Portal: https://cloud.google.com/support/

---

## References

- [Deployment Runbook](DEPLOYMENT_RUNBOOK.md)
- [Operations Runbook](OPERATIONS_RUNBOOK.md)
- [Incident Response Runbook](INCIDENT_RESPONSE_RUNBOOK.md)
- [Maintenance Runbook](MAINTENANCE_RUNBOOK.md)
- [AWS Disaster Recovery Whitepaper](https://aws.amazon.com/disaster-recovery/)
- [Kubernetes Disaster Recovery Best Practices](https://kubernetes.io/docs/tasks/administer-cluster/configure-upgrade-etcd/#backing-up-an-etcd-cluster)

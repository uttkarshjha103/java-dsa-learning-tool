# Deployment Runbook

## Overview

This runbook provides step-by-step procedures for deploying the Phishing Detection System to production. Follow these procedures carefully to ensure a successful deployment with zero downtime.

## Table of Contents

1. [Pre-Deployment Checklist](#pre-deployment-checklist)
2. [Infrastructure Setup](#infrastructure-setup)
3. [Database Deployment](#database-deployment)
4. [Cache Deployment](#cache-deployment)
5. [Application Deployment](#application-deployment)
6. [Monitoring Stack Deployment](#monitoring-stack-deployment)
7. [Post-Deployment Verification](#post-deployment-verification)
8. [Rollback Procedures](#rollback-procedures)

---

## Pre-Deployment Checklist

### Required Information

- [ ] Kubernetes cluster access configured
- [ ] Docker images built and pushed to registry
- [ ] API keys obtained:
  - [ ] Google Gemini API key
  - [ ] MISP API key and URL (optional)
  - [ ] AlienVault OTX API key (optional)
- [ ] Domain name configured (for ingress)
- [ ] TLS certificates ready (or cert-manager configured)
- [ ] Backup storage configured
- [ ] Monitoring tools installed (Prometheus, Grafana)

### Environment Variables

Prepare the following values:

```bash
# API Configuration
export SECRET_KEY="<generate-strong-random-key>"
export GEMINI_API_KEY="<your-gemini-api-key>"
export MISP_API_KEY="<your-misp-api-key>"
export MISP_URL="https://your-misp-instance.com"
export OTX_API_KEY="<your-otx-api-key>"

# Database Configuration
export MONGODB_PASSWORD="<generate-strong-password>"
export MONGODB_ROOT_PASSWORD="<generate-strong-password>"
export REDIS_PASSWORD="<generate-strong-password>"

# Domain Configuration
export API_DOMAIN="api.yourdomain.com"
export GRAFANA_DOMAIN="grafana.yourdomain.com"
```

### Generate Strong Passwords

```bash
# Generate random passwords
export SECRET_KEY=$(openssl rand -hex 32)
export MONGODB_PASSWORD=$(openssl rand -base64 32)
export MONGODB_ROOT_PASSWORD=$(openssl rand -base64 32)
export REDIS_PASSWORD=$(openssl rand -base64 32)

# Save to secure location
echo "SECRET_KEY=$SECRET_KEY" >> .env.production
echo "MONGODB_PASSWORD=$MONGODB_PASSWORD" >> .env.production
echo "MONGODB_ROOT_PASSWORD=$MONGODB_ROOT_PASSWORD" >> .env.production
echo "REDIS_PASSWORD=$REDIS_PASSWORD" >> .env.production

# Secure the file
chmod 600 .env.production
```

### Pre-Deployment Tests

- [ ] Docker images tested locally
- [ ] Unit tests passing (>90% coverage)
- [ ] Integration tests passing
- [ ] Property-based tests passing
- [ ] Load tests completed
- [ ] Security scan completed

---

## Infrastructure Setup

### Step 1: Create Kubernetes Namespace

```bash
cd phishing-detection-system/k8s

# Create namespace
kubectl apply -f namespace.yaml

# Verify namespace created
kubectl get namespace phishing-detection
```

**Expected Output:**
```
NAME                 STATUS   AGE
phishing-detection   Active   5s
```

### Step 2: Configure Secrets

```bash
# Option 1: Use interactive script
./update-secrets.sh

# Option 2: Manual creation
kubectl create secret generic phishing-api-secrets \
  --from-literal=SECRET_KEY="$SECRET_KEY" \
  --from-literal=GEMINI_API_KEY="$GEMINI_API_KEY" \
  --from-literal=MISP_API_KEY="$MISP_API_KEY" \
  --from-literal=MISP_URL="$MISP_URL" \
  --from-literal=OTX_API_KEY="$OTX_API_KEY" \
  --from-literal=MONGODB_PASSWORD="$MONGODB_PASSWORD" \
  --from-literal=MONGODB_ROOT_PASSWORD="$MONGODB_ROOT_PASSWORD" \
  --from-literal=REDIS_PASSWORD="$REDIS_PASSWORD" \
  -n phishing-detection

# Verify secrets created
kubectl get secrets -n phishing-detection
```

**Verification:**
```bash
# Check secret exists (don't display values)
kubectl describe secret phishing-api-secrets -n phishing-detection
```

### Step 3: Create ConfigMap

```bash
# Apply ConfigMap
kubectl apply -f configmap.yaml

# Verify ConfigMap
kubectl get configmap -n phishing-detection
kubectl describe configmap phishing-api-config -n phishing-detection
```

### Step 4: Create Persistent Volumes

```bash
# Apply PVC definitions
kubectl apply -f persistent-volumes.yaml

# Wait for PVCs to be bound
kubectl get pvc -n phishing-detection -w

# Verify all PVCs are bound
kubectl get pvc -n phishing-detection
```

**Expected Output:**
```
NAME                    STATUS   VOLUME                                     CAPACITY   ACCESS MODES
mongodb-data-pvc        Bound    pvc-xxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx     50Gi       RWO
mongodb-backup-pvc      Bound    pvc-xxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx     20Gi       RWO
redis-data-pvc          Bound    pvc-xxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx     10Gi       RWO
api-logs-pvc            Bound    pvc-xxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx     5Gi        RWO
api-screenshots-pvc     Bound    pvc-xxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx     10Gi       RWO
```

**Troubleshooting:**
- If PVCs stuck in Pending: Check storage class availability
- If no default storage class: Create one or specify storageClassName in PVC

### Step 5: Configure RBAC

```bash
# Apply RBAC configuration
kubectl apply -f rbac.yaml

# Verify service account created
kubectl get sa -n phishing-detection
kubectl describe sa phishing-api-sa -n phishing-detection
```

---

## Database Deployment

### Step 1: Deploy MongoDB

```bash
# Apply MongoDB deployment
kubectl apply -f mongodb-deployment.yaml

# Wait for MongoDB to be ready (timeout: 5 minutes)
kubectl wait --for=condition=ready pod -l app=mongodb \
  -n phishing-detection --timeout=300s

# Check MongoDB status
kubectl get pods -n phishing-detection -l app=mongodb
```

**Expected Output:**
```
NAME                       READY   STATUS    RESTARTS   AGE
mongodb-xxxxxxxxxx-xxxxx   1/1     Running   0          2m
```

### Step 2: Verify MongoDB Connection

```bash
# Test MongoDB connection
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  mongosh -u admin -p "$MONGODB_PASSWORD" --authenticationDatabase admin \
  --eval "db.adminCommand('ping')"
```

**Expected Output:**
```json
{ "ok": 1 }
```

### Step 3: Initialize MongoDB Database

```bash
# Create database and collections
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  mongosh -u admin -p "$MONGODB_PASSWORD" --authenticationDatabase admin <<EOF
use phishing_detection

// Create collections
db.createCollection("url_analyses")
db.createCollection("email_analyses")
db.createCollection("threat_intelligence")
db.createCollection("user_feedback")
db.createCollection("domain_reputation")

// Create indexes
db.url_analyses.createIndex({ "url": 1 })
db.url_analyses.createIndex({ "domain": 1 })
db.url_analyses.createIndex({ "timestamp": -1 })
db.url_analyses.createIndex({ "verdict": 1 })

db.email_analyses.createIndex({ "sender": 1 })
db.email_analyses.createIndex({ "timestamp": -1 })

db.threat_intelligence.createIndex({ "indicator": 1 }, { unique: true })
db.threat_intelligence.createIndex({ "indicator_type": 1 })
db.threat_intelligence.createIndex({ "last_updated": -1 })

db.user_feedback.createIndex({ "scan_id": 1 })
db.user_feedback.createIndex({ "timestamp": -1 })

db.domain_reputation.createIndex({ "domain": 1 }, { unique: true })
db.domain_reputation.createIndex({ "last_updated": -1 })

// Verify indexes
db.url_analyses.getIndexes()
EOF
```

### Step 4: Configure MongoDB Backup

```bash
# Apply backup CronJob
kubectl apply -f cronjob-backup.yaml

# Verify CronJob created
kubectl get cronjob -n phishing-detection

# Test backup manually
kubectl create job --from=cronjob/mongodb-backup \
  mongodb-backup-test -n phishing-detection

# Check backup job status
kubectl get jobs -n phishing-detection
kubectl logs job/mongodb-backup-test -n phishing-detection
```

---

## Cache Deployment

### Step 1: Deploy Redis

```bash
# Apply Redis deployment
kubectl apply -f redis-deployment.yaml

# Wait for Redis to be ready (timeout: 5 minutes)
kubectl wait --for=condition=ready pod -l app=redis \
  -n phishing-detection --timeout=300s

# Check Redis status
kubectl get pods -n phishing-detection -l app=redis
```

**Expected Output:**
```
NAME                     READY   STATUS    RESTARTS   AGE
redis-xxxxxxxxxx-xxxxx   1/1     Running   0          1m
```

### Step 2: Verify Redis Connection

```bash
# Test Redis connection
kubectl exec -it deployment/redis -n phishing-detection -- \
  redis-cli -a "$REDIS_PASSWORD" ping
```

**Expected Output:**
```
PONG
```

### Step 3: Configure Redis

```bash
# Check Redis configuration
kubectl exec -it deployment/redis -n phishing-detection -- \
  redis-cli -a "$REDIS_PASSWORD" CONFIG GET maxmemory

# Set memory policy (if needed)
kubectl exec -it deployment/redis -n phishing-detection -- \
  redis-cli -a "$REDIS_PASSWORD" CONFIG SET maxmemory-policy allkeys-lru

# Verify configuration
kubectl exec -it deployment/redis -n phishing-detection -- \
  redis-cli -a "$REDIS_PASSWORD" INFO memory
```

---

## Application Deployment

### Step 1: Deploy API Backend

```bash
# Apply API deployment
kubectl apply -f api-deployment.yaml

# Wait for API pods to be ready (timeout: 5 minutes)
kubectl wait --for=condition=ready pod -l app=phishing-api \
  -n phishing-detection --timeout=300s

# Check API status
kubectl get pods -n phishing-detection -l app=phishing-api
```

**Expected Output:**
```
NAME                            READY   STATUS    RESTARTS   AGE
phishing-api-xxxxxxxxxx-xxxxx   1/1     Running   0          2m
phishing-api-xxxxxxxxxx-xxxxx   1/1     Running   0          2m
phishing-api-xxxxxxxxxx-xxxxx   1/1     Running   0          2m
```

### Step 2: Verify API Health

```bash
# Port-forward to API
kubectl port-forward svc/phishing-api-service 8000:8000 -n phishing-detection &

# Test health endpoint
curl http://localhost:8000/api/v1/health

# Test metrics endpoint
curl http://localhost:8000/metrics

# Stop port-forward
pkill -f "port-forward.*8000"
```

**Expected Health Response:**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "timestamp": "2024-01-15T10:30:00Z",
  "checks": {
    "database": "healthy",
    "cache": "healthy",
    "external_apis": "healthy"
  }
}
```

### Step 3: Configure Auto-Scaling

```bash
# Apply HPA configuration
kubectl apply -f hpa.yaml

# Verify HPA created
kubectl get hpa -n phishing-detection

# Check HPA status
kubectl describe hpa phishing-api-hpa -n phishing-detection
```

**Expected Output:**
```
NAME                REFERENCE                 TARGETS         MINPODS   MAXPODS   REPLICAS
phishing-api-hpa    Deployment/phishing-api   20%/70%, 30%/80%   3         10        3
```

### Step 4: Configure Pod Disruption Budget

```bash
# Apply PDB
kubectl apply -f pod-disruption-budget.yaml

# Verify PDB
kubectl get pdb -n phishing-detection
```

### Step 5: Configure Network Policies

```bash
# Apply network policies
kubectl apply -f network-policy.yaml

# Verify network policies
kubectl get networkpolicy -n phishing-detection
kubectl describe networkpolicy api-network-policy -n phishing-detection
```

### Step 6: Configure Ingress

```bash
# Update ingress.yaml with your domain
sed -i "s/phishing-api.yourdomain.com/$API_DOMAIN/g" ingress.yaml

# Apply ingress
kubectl apply -f ingress.yaml

# Verify ingress created
kubectl get ingress -n phishing-detection
kubectl describe ingress phishing-api-ingress -n phishing-detection
```

**Wait for Ingress IP/Hostname:**
```bash
# Watch for external IP
kubectl get ingress -n phishing-detection -w
```

### Step 7: Configure DNS

```bash
# Get ingress IP/hostname
INGRESS_IP=$(kubectl get ingress phishing-api-ingress -n phishing-detection \
  -o jsonpath='{.status.loadBalancer.ingress[0].ip}')

echo "Configure DNS A record:"
echo "$API_DOMAIN -> $INGRESS_IP"
```

**DNS Configuration:**
- Create A record: `api.yourdomain.com` → `<INGRESS_IP>`
- Wait for DNS propagation (5-30 minutes)
- Verify: `nslookup api.yourdomain.com`

---

## Monitoring Stack Deployment

### Step 1: Deploy ELK Stack

```bash
# Deploy Elasticsearch
kubectl apply -f elasticsearch-deployment.yaml

# Wait for Elasticsearch
kubectl wait --for=condition=ready pod -l app=elasticsearch \
  -n phishing-detection --timeout=600s

# Deploy Logstash
kubectl apply -f logstash-deployment.yaml

# Deploy Kibana
kubectl apply -f kibana-deployment.yaml

# Deploy Filebeat
kubectl apply -f filebeat-daemonset.yaml

# Verify ELK stack
kubectl get pods -n phishing-detection | grep -E "elasticsearch|logstash|kibana|filebeat"
```

### Step 2: Configure Prometheus Monitoring

```bash
# Apply ServiceMonitor
kubectl apply -f service-monitor.yaml

# Verify ServiceMonitor
kubectl get servicemonitor -n phishing-detection
```

### Step 3: Import Grafana Dashboards

```bash
# Port-forward to Grafana
kubectl port-forward -n monitoring svc/prometheus-grafana 3000:80 &

# Get Grafana admin password
GRAFANA_PASSWORD=$(kubectl get secret -n monitoring prometheus-grafana \
  -o jsonpath="{.data.admin-password}" | base64 -d)

echo "Grafana admin password: $GRAFANA_PASSWORD"

# Access Grafana at http://localhost:3000
# Import dashboard from k8s/monitoring/grafana-dashboard-health.json
```

### Step 4: Configure Alerting

```bash
# Verify PrometheusRule created
kubectl get prometheusrule -n phishing-detection

# Configure Alertmanager (if using)
kubectl apply -f - <<EOF
apiVersion: v1
kind: ConfigMap
metadata:
  name: alertmanager-config
  namespace: monitoring
data:
  alertmanager.yml: |
    route:
      receiver: 'slack'
      group_by: ['alertname', 'cluster']
      group_wait: 10s
      group_interval: 10s
      repeat_interval: 12h
    receivers:
    - name: 'slack'
      slack_configs:
      - api_url: 'YOUR_SLACK_WEBHOOK_URL'
        channel: '#phishing-detection-alerts'
        title: 'Phishing Detection Alert'
        text: '{{ range .Alerts }}{{ .Annotations.description }}{{ end }}'
EOF
```

### Step 5: Deploy Jaeger Tracing

```bash
# Deploy Jaeger (if not already deployed)
kubectl create namespace observability
kubectl apply -f https://raw.githubusercontent.com/jaegertracing/jaeger-operator/main/deploy/crds/jaegertracing.io_jaegers_crd.yaml
kubectl apply -f https://raw.githubusercontent.com/jaegertracing/jaeger-operator/main/deploy/service_account.yaml
kubectl apply -f https://raw.githubusercontent.com/jaegertracing/jaeger-operator/main/deploy/role.yaml
kubectl apply -f https://raw.githubusercontent.com/jaegertracing/jaeger-operator/main/deploy/role_binding.yaml
kubectl apply -f https://raw.githubusercontent.com/jaegertracing/jaeger-operator/main/deploy/operator.yaml

# Create Jaeger instance
kubectl apply -f - <<EOF
apiVersion: jaegertracing.io/v1
kind: Jaeger
metadata:
  name: phishing-detection-jaeger
  namespace: phishing-detection
spec:
  strategy: production
  storage:
    type: elasticsearch
    options:
      es:
        server-urls: http://elasticsearch:9200
EOF

# Verify Jaeger deployment
kubectl get jaeger -n phishing-detection
```

---

## Post-Deployment Verification

### Step 1: Verify All Pods Running

```bash
# Check all pods
kubectl get pods -n phishing-detection

# All pods should be Running with 1/1 or higher READY
```

**Expected Output:**
```
NAME                            READY   STATUS    RESTARTS   AGE
phishing-api-xxxxxxxxxx-xxxxx   1/1     Running   0          5m
phishing-api-xxxxxxxxxx-xxxxx   1/1     Running   0          5m
phishing-api-xxxxxxxxxx-xxxxx   1/1     Running   0          5m
mongodb-xxxxxxxxxx-xxxxx        1/1     Running   0          10m
redis-xxxxxxxxxx-xxxxx          1/1     Running   0          8m
elasticsearch-xxxxxxxxxx-xxxxx  1/1     Running   0          7m
logstash-xxxxxxxxxx-xxxxx       1/1     Running   0          6m
kibana-xxxxxxxxxx-xxxxx         1/1     Running   0          5m
filebeat-xxxxx                  1/1     Running   0          4m
```

### Step 2: Verify Services

```bash
# Check all services
kubectl get svc -n phishing-detection

# Verify endpoints
kubectl get endpoints -n phishing-detection
```

### Step 3: Run Health Checks

```bash
# Use verification script
./verify-deployment.sh

# Or manual verification
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  curl http://localhost:8000/api/v1/health
```

### Step 4: Test API Endpoints

```bash
# Test URL analysis endpoint
curl -X POST "https://$API_DOMAIN/api/v1/analyze/url" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -d '{"url": "https://example.com"}'

# Test domain reputation endpoint
curl "https://$API_DOMAIN/api/v1/reputation/example.com" \
  -H "Authorization: Bearer YOUR_API_KEY"

# Test metrics endpoint
curl "https://$API_DOMAIN/metrics"
```

### Step 5: Verify Monitoring

```bash
# Check Prometheus targets
kubectl port-forward -n monitoring svc/prometheus-operated 9090:9090 &
# Access http://localhost:9090/targets

# Check Grafana dashboards
kubectl port-forward -n monitoring svc/prometheus-grafana 3000:80 &
# Access http://localhost:3000

# Check Jaeger traces
kubectl port-forward -n phishing-detection svc/phishing-detection-jaeger-query 16686:16686 &
# Access http://localhost:16686
```

### Step 6: Verify Logging

```bash
# Check Kibana
kubectl port-forward -n phishing-detection svc/kibana 5601:5601 &
# Access http://localhost:5601

# Verify logs are being collected
kubectl logs -n phishing-detection daemonset/filebeat
```

### Step 7: Load Testing

```bash
# Run load test (optional)
kubectl run load-test --image=williamyeh/hey:latest --rm -it -- \
  -z 60s -c 10 -q 10 "https://$API_DOMAIN/api/v1/health"
```

### Step 8: Security Verification

```bash
# Verify network policies
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  curl http://mongodb:27017
# Should succeed

kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  curl http://google.com
# Should succeed (external access allowed)

# Verify RBAC
kubectl auth can-i get pods --as=system:serviceaccount:phishing-detection:phishing-api-sa -n phishing-detection
# Should return "yes"
```

---

## Rollback Procedures

### Scenario 1: Application Rollback

```bash
# View rollout history
kubectl rollout history deployment/phishing-api -n phishing-detection

# Rollback to previous version
kubectl rollout undo deployment/phishing-api -n phishing-detection

# Rollback to specific revision
kubectl rollout undo deployment/phishing-api -n phishing-detection --to-revision=2

# Monitor rollback
kubectl rollout status deployment/phishing-api -n phishing-detection
```

### Scenario 2: Database Rollback

```bash
# Stop API to prevent writes
kubectl scale deployment phishing-api --replicas=0 -n phishing-detection

# List available backups
kubectl exec -it deployment/mongodb -n phishing-detection -- ls -la /backup

# Restore from backup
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

# Restart API
kubectl scale deployment phishing-api --replicas=3 -n phishing-detection
```

### Scenario 3: Configuration Rollback

```bash
# Rollback ConfigMap
kubectl rollout undo configmap/phishing-api-config -n phishing-detection

# Restart pods to pick up old config
kubectl rollout restart deployment/phishing-api -n phishing-detection
```

### Scenario 4: Complete Rollback

```bash
# Delete all resources
kubectl delete namespace phishing-detection

# Restore from previous deployment
kubectl apply -f k8s/backup/previous-deployment/
```

---

## Deployment Validation Checklist

- [ ] All pods are running and ready
- [ ] All services have endpoints
- [ ] Health checks passing
- [ ] API endpoints responding correctly
- [ ] Database connections working
- [ ] Cache connections working
- [ ] Monitoring collecting metrics
- [ ] Logging collecting logs
- [ ] Tracing collecting traces
- [ ] Alerts configured and firing (test)
- [ ] Backups configured and tested
- [ ] Auto-scaling working
- [ ] Network policies enforced
- [ ] TLS certificates valid
- [ ] DNS resolving correctly
- [ ] Load testing passed
- [ ] Security scan passed
- [ ] Documentation updated

---

## Troubleshooting Common Issues

### Issue: Pods in CrashLoopBackOff

**Diagnosis:**
```bash
kubectl logs <pod-name> -n phishing-detection --previous
kubectl describe pod <pod-name> -n phishing-detection
```

**Common Causes:**
- Missing secrets
- Database connection failure
- Configuration error
- Out of memory

### Issue: Ingress Not Working

**Diagnosis:**
```bash
kubectl describe ingress phishing-api-ingress -n phishing-detection
kubectl logs -n ingress-nginx deployment/ingress-nginx-controller
```

**Common Causes:**
- Ingress controller not installed
- DNS not configured
- TLS certificate issue

### Issue: High Response Times

**Diagnosis:**
```bash
kubectl top pods -n phishing-detection
kubectl logs -f deployment/phishing-api -n phishing-detection | grep "slow"
```

**Common Causes:**
- Insufficient resources
- Database slow queries
- Cache misses
- External API latency

---

## Post-Deployment Tasks

1. **Update Documentation**
   - Record deployment date and version
   - Update runbooks with any changes
   - Document any issues encountered

2. **Monitor for 24 Hours**
   - Watch metrics and logs
   - Verify alerts are working
   - Check for any errors

3. **Notify Stakeholders**
   - Send deployment notification
   - Provide API endpoint URLs
   - Share monitoring dashboard links

4. **Schedule Follow-up**
   - Review performance after 1 week
   - Optimize based on real traffic
   - Plan next deployment

---

## Support Contacts

- **On-Call Engineer**: [PagerDuty rotation]
- **Engineering Team**: #phishing-detection-eng
- **Platform Team**: #platform-support
- **Database Team**: #database-support

## References

- [Operations Runbook](OPERATIONS_RUNBOOK.md)
- [Incident Response Runbook](INCIDENT_RESPONSE_RUNBOOK.md)
- [Kubernetes Deployment Guide](../../KUBERNETES_DEPLOYMENT.md)
- [Monitoring and Alerting](../MONITORING_AND_ALERTING.md)

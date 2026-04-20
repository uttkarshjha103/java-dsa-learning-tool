# Kubernetes Deployment Documentation

## Overview

This document provides comprehensive guidance for deploying the Phishing Detection System on Kubernetes. The deployment includes production-ready configurations for high availability, auto-scaling, monitoring, and security.

## Architecture

### Components

1. **FastAPI Backend** (phishing-api)
   - 3-10 replicas (auto-scaled)
   - 2 CPU cores, 4 GB RAM per pod
   - Health checks and readiness probes
   - Rolling updates with zero downtime

2. **MongoDB Database**
   - 1 replica (stateful)
   - 2 CPU cores, 4 GB RAM
   - 50 GB persistent storage
   - Automated daily backups

3. **Redis Cache**
   - 1 replica
   - 1 CPU core, 2 GB RAM
   - 10 GB persistent storage
   - AOF persistence enabled

4. **Supporting Resources**
   - Ingress for external access
   - HPA for auto-scaling
   - Network policies for security
   - Service monitors for Prometheus
   - CronJobs for backups and sync

## Directory Structure

```
k8s/
├── README.md                      # Detailed deployment guide
├── QUICKSTART.md                  # Quick start guide
├── namespace.yaml                 # Namespace definition
├── configmap.yaml                 # Configuration data
├── secrets.yaml                   # Sensitive credentials (template)
├── persistent-volumes.yaml        # Storage claims
├── mongodb-deployment.yaml        # MongoDB deployment
├── redis-deployment.yaml          # Redis deployment
├── api-deployment.yaml            # API deployment
├── hpa.yaml                       # Horizontal Pod Autoscaler
├── ingress.yaml                   # Ingress configuration
├── network-policy.yaml            # Network security
├── service-monitor.yaml           # Prometheus monitoring
├── pod-disruption-budget.yaml     # High availability
├── rbac.yaml                      # Access control
├── cronjob-backup.yaml            # Automated tasks
├── kustomization.yaml             # Kustomize configuration
├── deploy.sh                      # Deployment script
├── cleanup.sh                     # Cleanup script
├── update-secrets.sh              # Secrets configuration
├── verify-deployment.sh           # Health verification
└── overlays/                      # Environment-specific configs
    ├── development/
    ├── staging/
    └── production/
```

## Prerequisites

### Required

1. **Kubernetes Cluster** (v1.24 or higher)
   - Minikube (local development)
   - AWS EKS
   - Google GKE
   - Azure AKS
   - Self-managed cluster

2. **kubectl** CLI tool
   ```bash
   # Install kubectl
   curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
   chmod +x kubectl
   sudo mv kubectl /usr/local/bin/
   ```

3. **Docker Image**
   ```bash
   # Build the production image
   cd phishing-detection-system
   docker build -t phishing-detection-api:latest -f Dockerfile.prod .
   
   # Tag for your registry
   docker tag phishing-detection-api:latest your-registry/phishing-detection-api:latest
   
   # Push to registry
   docker push your-registry/phishing-detection-api:latest
   ```

4. **Storage Provisioner**
   - Dynamic volume provisioning must be available
   - Default storage class configured

### Optional

1. **Ingress Controller**
   ```bash
   # Nginx Ingress Controller
   kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.8.1/deploy/static/provider/cloud/deploy.yaml
   
   # Or AWS ALB Ingress Controller
   kubectl apply -k "github.com/aws/eks-charts/stable/aws-load-balancer-controller//crds?ref=master"
   ```

2. **Prometheus Operator** (for monitoring)
   ```bash
   helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
   helm install prometheus prometheus-community/kube-prometheus-stack
   ```

3. **Cert Manager** (for TLS certificates)
   ```bash
   kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.13.0/cert-manager.yaml
   ```

## Deployment Methods

### Method 1: Automated Script (Recommended)

```bash
cd k8s

# 1. Configure secrets
./update-secrets.sh

# 2. Deploy everything
./deploy.sh

# 3. Verify deployment
./verify-deployment.sh
```

### Method 2: Manual kubectl

```bash
cd k8s

# Apply in order
kubectl apply -f namespace.yaml
kubectl apply -f configmap.yaml
kubectl apply -f secrets.yaml
kubectl apply -f persistent-volumes.yaml
kubectl apply -f mongodb-deployment.yaml
kubectl apply -f redis-deployment.yaml

# Wait for databases
kubectl wait --for=condition=ready pod -l app=mongodb -n phishing-detection --timeout=300s
kubectl wait --for=condition=ready pod -l app=redis -n phishing-detection --timeout=300s

# Deploy API and supporting resources
kubectl apply -f rbac.yaml
kubectl apply -f api-deployment.yaml
kubectl apply -f hpa.yaml
kubectl apply -f ingress.yaml
kubectl apply -f network-policy.yaml
kubectl apply -f pod-disruption-budget.yaml
kubectl apply -f cronjob-backup.yaml
kubectl apply -f service-monitor.yaml
```

### Method 3: Kustomize

```bash
# Base deployment
kubectl apply -k k8s/

# Or environment-specific
kubectl apply -k k8s/overlays/development/
kubectl apply -k k8s/overlays/staging/
kubectl apply -k k8s/overlays/production/
```

## Configuration

### Secrets Management

**Development/Testing:**
```bash
# Use the interactive script
./update-secrets.sh
```

**Production (AWS Secrets Manager):**
```bash
# Install External Secrets Operator
helm repo add external-secrets https://charts.external-secrets.io
helm install external-secrets external-secrets/external-secrets

# Create SecretStore
kubectl apply -f - <<EOF
apiVersion: external-secrets.io/v1beta1
kind: SecretStore
metadata:
  name: aws-secrets-manager
  namespace: phishing-detection
spec:
  provider:
    aws:
      service: SecretsManager
      region: us-east-1
      auth:
        jwt:
          serviceAccountRef:
            name: external-secrets-sa
EOF

# Create ExternalSecret
kubectl apply -f - <<EOF
apiVersion: external-secrets.io/v1beta1
kind: ExternalSecret
metadata:
  name: phishing-api-secrets
  namespace: phishing-detection
spec:
  refreshInterval: 1h
  secretStoreRef:
    name: aws-secrets-manager
    kind: SecretStore
  target:
    name: phishing-api-secrets
  data:
  - secretKey: GEMINI_API_KEY
    remoteRef:
      key: phishing-detection/gemini-api-key
EOF
```

### Resource Sizing

**Development:**
- API: 1 replica, 500m CPU, 1 GB RAM
- MongoDB: 500m CPU, 1 GB RAM, 10 GB storage
- Redis: 250m CPU, 512 MB RAM, 2 GB storage

**Staging:**
- API: 2-5 replicas, 1 CPU, 2 GB RAM
- MongoDB: 1 CPU, 2 GB RAM, 30 GB storage
- Redis: 500m CPU, 1 GB RAM, 5 GB storage

**Production:**
- API: 5-20 replicas, 2 CPU, 4 GB RAM
- MongoDB: 2 CPU, 4 GB RAM, 100 GB storage
- Redis: 1 CPU, 2 GB RAM, 20 GB storage

### Ingress Configuration

**Nginx Ingress with Let's Encrypt:**
```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: phishing-api-ingress
  namespace: phishing-detection
  annotations:
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
spec:
  ingressClassName: nginx
  tls:
  - hosts:
    - api.yourdomain.com
    secretName: phishing-api-tls
  rules:
  - host: api.yourdomain.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: phishing-api-service
            port:
              number: 8000
```

**AWS ALB Ingress:**
```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: phishing-api-ingress
  namespace: phishing-detection
  annotations:
    alb.ingress.kubernetes.io/scheme: internet-facing
    alb.ingress.kubernetes.io/target-type: ip
    alb.ingress.kubernetes.io/certificate-arn: arn:aws:acm:region:account:certificate/id
spec:
  ingressClassName: alb
  rules:
  - host: api.yourdomain.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: phishing-api-service
            port:
              number: 8000
```

## Monitoring & Observability

### Prometheus Metrics

The API exposes metrics at `/metrics`:
- `http_requests_total` - Total HTTP requests
- `http_request_duration_seconds` - Request latency
- `cache_hits_total` - Cache hits
- `cache_misses_total` - Cache misses
- `detection_requests_total` - Detection requests by type

### Grafana Dashboards

Import the pre-built dashboard:
```bash
# Get Grafana admin password
kubectl get secret -n monitoring prometheus-grafana -o jsonpath="{.data.admin-password}" | base64 -d

# Port forward to Grafana
kubectl port-forward -n monitoring svc/prometheus-grafana 3000:80

# Access at http://localhost:3000
# Import dashboard from k8s/monitoring/grafana-dashboard.json
```

### Alerts

Pre-configured alerts in `service-monitor.yaml`:
- High API response time (>500ms)
- High error rate (>1%)
- API/Database down
- Low cache hit rate (<50%)

Configure alert routing:
```yaml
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
        channel: '#alerts'
        title: 'Phishing Detection Alert'
```

## Backup & Recovery

### Automated Backups

MongoDB backups run daily at 2 AM:
```bash
# Check backup CronJob
kubectl get cronjob mongodb-backup -n phishing-detection

# View recent backup jobs
kubectl get jobs -n phishing-detection | grep backup

# Check backup logs
kubectl logs job/mongodb-backup-XXXXXX -n phishing-detection
```

### Manual Backup

```bash
# Create immediate backup
kubectl create job --from=cronjob/mongodb-backup mongodb-backup-$(date +%Y%m%d) -n phishing-detection

# Wait for completion
kubectl wait --for=condition=complete job/mongodb-backup-$(date +%Y%m%d) -n phishing-detection --timeout=600s
```

### Restore Procedure

```bash
# 1. List available backups
kubectl exec -it deployment/mongodb -n phishing-detection -- ls -la /backup

# 2. Stop API to prevent writes
kubectl scale deployment phishing-api --replicas=0 -n phishing-detection

# 3. Restore from backup
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  mongorestore \
    --host=localhost \
    --port=27017 \
    --username=admin \
    --password=$MONGODB_PASSWORD \
    --authenticationDatabase=admin \
    --db=phishing_detection \
    --drop \
    /backup/mongodb_backup_YYYYMMDD_HHMMSS/phishing_detection

# 4. Restart API
kubectl scale deployment phishing-api --replicas=3 -n phishing-detection
```

## Security Best Practices

### 1. Network Policies

Network policies are configured to:
- Restrict API to only access MongoDB and Redis
- Block direct external access to databases
- Allow only necessary egress traffic

### 2. RBAC

Service accounts have minimal permissions:
```bash
# View service account permissions
kubectl describe sa phishing-api-sa -n phishing-detection
kubectl describe role phishing-api-role -n phishing-detection
```

### 3. Secrets Management

- Never commit secrets to version control
- Use external secret management in production
- Rotate secrets regularly
- Use strong, randomly generated passwords

### 4. Pod Security

```yaml
# Add to api-deployment.yaml
securityContext:
  runAsNonRoot: true
  runAsUser: 1000
  fsGroup: 1000
  capabilities:
    drop:
    - ALL
  readOnlyRootFilesystem: true
```

### 5. Image Security

```bash
# Scan images for vulnerabilities
docker scan phishing-detection-api:latest

# Use specific image tags (not :latest)
image: phishing-detection-api:v1.2.3

# Pull from private registry
imagePullSecrets:
- name: registry-credentials
```

## Scaling

### Horizontal Scaling (API)

Auto-scaling is configured via HPA:
```bash
# View HPA status
kubectl get hpa -n phishing-detection

# Manually scale
kubectl scale deployment phishing-api --replicas=10 -n phishing-detection
```

### Vertical Scaling (Resources)

Update resource limits:
```bash
kubectl set resources deployment phishing-api \
  --requests=cpu=2,memory=4Gi \
  --limits=cpu=4,memory=8Gi \
  -n phishing-detection
```

### Cluster Scaling

**AWS EKS:**
```bash
# Install cluster autoscaler
kubectl apply -f https://raw.githubusercontent.com/kubernetes/autoscaler/master/cluster-autoscaler/cloudprovider/aws/examples/cluster-autoscaler-autodiscover.yaml

# Configure autoscaler
kubectl -n kube-system edit deployment cluster-autoscaler
```

## Troubleshooting

### Common Issues

**1. Pods in CrashLoopBackOff**
```bash
# Check pod logs
kubectl logs <pod-name> -n phishing-detection --previous

# Check events
kubectl describe pod <pod-name> -n phishing-detection

# Common causes:
# - Missing secrets
# - Database connection failure
# - Image pull errors
```

**2. API Not Responding**
```bash
# Check pod status
kubectl get pods -l app=phishing-api -n phishing-detection

# Test health endpoint
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  curl http://localhost:8000/api/v1/health

# Check service endpoints
kubectl get endpoints phishing-api-service -n phishing-detection
```

**3. Database Connection Errors**
```bash
# Test MongoDB connection
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  mongosh -u admin -p $MONGODB_PASSWORD --authenticationDatabase admin

# Check MongoDB logs
kubectl logs deployment/mongodb -n phishing-detection

# Verify service DNS
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  nslookup mongodb-service
```

**4. High Memory Usage**
```bash
# Check resource usage
kubectl top pods -n phishing-detection

# Increase memory limits
kubectl set resources deployment phishing-api \
  --limits=memory=8Gi -n phishing-detection
```

**5. Ingress Not Working**
```bash
# Check ingress status
kubectl describe ingress phishing-api-ingress -n phishing-detection

# Check ingress controller
kubectl logs -n ingress-nginx deployment/ingress-nginx-controller

# Verify DNS
nslookup api.yourdomain.com
```

## Maintenance

### Rolling Updates

```bash
# Update image
kubectl set image deployment/phishing-api \
  api=phishing-detection-api:v2.0.0 \
  -n phishing-detection

# Monitor rollout
kubectl rollout status deployment/phishing-api -n phishing-detection

# Rollback if needed
kubectl rollout undo deployment/phishing-api -n phishing-detection

# View rollout history
kubectl rollout history deployment/phishing-api -n phishing-detection
```

### Database Maintenance

```bash
# Compact MongoDB collections
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  mongosh -u admin -p $MONGODB_PASSWORD --authenticationDatabase admin \
  --eval "db.getSiblingDB('phishing_detection').runCommand({compact: 'url_analyses'})"

# Clear Redis cache
kubectl exec -it deployment/redis -n phishing-detection -- \
  redis-cli -a $REDIS_PASSWORD FLUSHDB
```

### Log Management

```bash
# View logs
kubectl logs -f deployment/phishing-api -n phishing-detection

# View logs from all replicas
kubectl logs -f deployment/phishing-api -n phishing-detection --all-containers=true

# Export logs
kubectl logs deployment/phishing-api -n phishing-detection > api-logs.txt
```

## Performance Tuning

### API Optimization

1. **Increase workers:**
   ```yaml
   env:
   - name: WORKERS
     value: "16"
   ```

2. **Tune connection pools:**
   ```yaml
   env:
   - name: MONGODB_MAX_POOL_SIZE
     value: "100"
   - name: REDIS_MAX_CONNECTIONS
     value: "50"
   ```

3. **Enable caching:**
   ```yaml
   env:
   - name: CACHE_TTL
     value: "3600"
   ```

### Database Optimization

1. **MongoDB indexes:**
   ```bash
   kubectl exec -it deployment/mongodb -n phishing-detection -- \
     mongosh -u admin -p $MONGODB_PASSWORD --authenticationDatabase admin \
     --eval "db.getSiblingDB('phishing_detection').url_analyses.getIndexes()"
   ```

2. **Redis memory policy:**
   ```yaml
   # In redis-config ConfigMap
   maxmemory-policy: allkeys-lru
   maxmemory: 2gb
   ```

## Cleanup

```bash
# Use cleanup script
./cleanup.sh

# Or manual cleanup
kubectl delete namespace phishing-detection

# Delete PVCs (if not deleted with namespace)
kubectl delete pvc --all -n phishing-detection
```

## Production Checklist

- [ ] Secrets configured with strong passwords
- [ ] TLS certificates configured
- [ ] External secret management set up
- [ ] Backup retention policy configured
- [ ] Monitoring and alerting configured
- [ ] Log aggregation set up
- [ ] Network policies enabled
- [ ] Resource quotas configured
- [ ] Disaster recovery plan documented
- [ ] Runbooks created for common issues
- [ ] Auto-scaling policies tested
- [ ] CI/CD pipeline configured
- [ ] Load testing completed
- [ ] Security audit performed
- [ ] Documentation updated

## Support & Resources

- [Kubernetes Documentation](https://kubernetes.io/docs/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [MongoDB on Kubernetes](https://www.mongodb.com/kubernetes)
- [Redis on Kubernetes](https://redis.io/docs/getting-started/install-stack/kubernetes/)

For issues or questions, check:
1. Pod logs: `kubectl logs -f deployment/phishing-api -n phishing-detection`
2. Events: `kubectl get events -n phishing-detection --sort-by='.lastTimestamp'`
3. Health endpoint: `curl http://localhost:8000/api/v1/health`

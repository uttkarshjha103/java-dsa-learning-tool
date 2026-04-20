# Kubernetes Deployment Guide - Phishing Detection System

This directory contains production-ready Kubernetes manifests for deploying the Phishing Detection System.

## Architecture Overview

The system consists of the following components:

- **FastAPI Backend** (3+ replicas with HPA): Main detection API
- **MongoDB** (1 replica): Primary database for storing analyses and threat data
- **Redis** (1 replica): Caching layer for domain reputation and results
- **Ingress**: External access with TLS termination
- **CronJobs**: Automated backups and threat intelligence synchronization

## Prerequisites

1. **Kubernetes Cluster** (v1.24+)
   - Minikube (local development)
   - EKS (AWS)
   - GKE (Google Cloud)
   - AKS (Azure)

2. **kubectl** CLI tool installed and configured

3. **Docker images** built and available:
   ```bash
   docker build -t phishing-detection-api:latest -f Dockerfile.prod .
   ```

4. **Storage provisioner** configured (for PersistentVolumes)

5. **Ingress controller** installed:
   - Nginx Ingress Controller, or
   - AWS ALB Ingress Controller

6. **Optional**: Prometheus Operator (for monitoring)

## Quick Start

### 1. Update Secrets

**IMPORTANT**: Before deployment, update the secrets in `secrets.yaml`:

```bash
# Edit secrets.yaml and replace all CHANGE_ME values
kubectl create secret generic phishing-api-secrets \
  --from-literal=SECRET_KEY="your-secret-key" \
  --from-literal=GEMINI_API_KEY="your-gemini-key" \
  --from-literal=MISP_API_KEY="your-misp-key" \
  --from-literal=OTX_API_KEY="your-otx-key" \
  --from-literal=MISP_URL="https://your-misp-instance.com" \
  -n phishing-detection --dry-run=client -o yaml > secrets.yaml
```

### 2. Deploy All Resources

```bash
# Apply all manifests in order
kubectl apply -f namespace.yaml
kubectl apply -f configmap.yaml
kubectl apply -f secrets.yaml
kubectl apply -f persistent-volumes.yaml
kubectl apply -f mongodb-deployment.yaml
kubectl apply -f redis-deployment.yaml

# Wait for databases to be ready
kubectl wait --for=condition=ready pod -l app=mongodb -n phishing-detection --timeout=300s
kubectl wait --for=condition=ready pod -l app=redis -n phishing-detection --timeout=300s

# Deploy API
kubectl apply -f api-deployment.yaml
kubectl apply -f hpa.yaml
kubectl apply -f ingress.yaml
kubectl apply -f network-policy.yaml
kubectl apply -f pod-disruption-budget.yaml
kubectl apply -f rbac.yaml
kubectl apply -f cronjob-backup.yaml

# Optional: Deploy monitoring
kubectl apply -f service-monitor.yaml
```

### 3. Verify Deployment

```bash
# Check all pods are running
kubectl get pods -n phishing-detection

# Check services
kubectl get svc -n phishing-detection

# Check ingress
kubectl get ingress -n phishing-detection

# View logs
kubectl logs -f deployment/phishing-api -n phishing-detection
```

### 4. Access the API

```bash
# Port forward for local access
kubectl port-forward svc/phishing-api-service 8000:8000 -n phishing-detection

# Test health endpoint
curl http://localhost:8000/api/v1/health
```

## Using Kustomize (Recommended)

```bash
# Deploy using kustomize
kubectl apply -k .

# Or with kubectl kustomize
kubectl kustomize . | kubectl apply -f -
```

## Configuration

### Resource Limits

Default resource allocations:

| Component | CPU Request | CPU Limit | Memory Request | Memory Limit |
|-----------|-------------|-----------|----------------|--------------|
| API       | 1 core      | 2 cores   | 2 GB           | 4 GB         |
| MongoDB   | 1 core      | 2 cores   | 2 GB           | 4 GB         |
| Redis     | 0.5 core    | 1 core    | 1 GB           | 2 GB         |

Adjust in respective deployment files based on your workload.

### Horizontal Pod Autoscaling

The API automatically scales between 3-10 replicas based on:
- CPU utilization: 70%
- Memory utilization: 80%

Modify `hpa.yaml` to adjust scaling behavior.

### Storage

Default storage allocations:

| Volume              | Size  | Purpose                    |
|---------------------|-------|----------------------------|
| mongodb-data-pvc    | 50 GB | MongoDB data directory     |
| mongodb-backup-pvc  | 20 GB | MongoDB backups            |
| redis-data-pvc      | 10 GB | Redis persistence          |
| api-logs-pvc        | 5 GB  | API logs                   |
| api-screenshots-pvc | 10 GB | Visual analysis screenshots|

Adjust in `persistent-volumes.yaml` based on your needs.

## Ingress Configuration

### Nginx Ingress

The default configuration uses Nginx Ingress Controller with:
- TLS termination
- Rate limiting (100 req/s)
- CORS enabled
- Security headers

Update `ingress.yaml` with your domain:
```yaml
spec:
  tls:
  - hosts:
    - phishing-api.yourdomain.com
  rules:
  - host: phishing-api.yourdomain.com
```

### AWS ALB Ingress

For AWS deployments, use the ALB ingress configuration:
```bash
kubectl apply -f ingress.yaml --selector=ingress-class=alb
```

Update the certificate ARN in `ingress.yaml`.

## Monitoring

### Prometheus & Grafana

If you have Prometheus Operator installed:

```bash
# Deploy ServiceMonitor and PrometheusRule
kubectl apply -f service-monitor.yaml

# View metrics
kubectl port-forward svc/prometheus-operated 9090:9090 -n monitoring
```

### Alerts

Pre-configured alerts:
- High API response time (>500ms)
- High error rate (>1%)
- API/Database down
- Low cache hit rate (<50%)

## Backup & Recovery

### Automated Backups

MongoDB backups run daily at 2 AM via CronJob:

```bash
# Check backup jobs
kubectl get cronjobs -n phishing-detection

# View backup logs
kubectl logs -l job-name=mongodb-backup -n phishing-detection
```

### Manual Backup

```bash
# Create manual backup
kubectl create job --from=cronjob/mongodb-backup mongodb-backup-manual -n phishing-detection
```

### Restore from Backup

```bash
# List available backups
kubectl exec -it deployment/mongodb -n phishing-detection -- ls -la /backup

# Restore specific backup
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  mongorestore \
    --host=localhost \
    --port=27017 \
    --username=admin \
    --password=$MONGODB_PASSWORD \
    --authenticationDatabase=admin \
    --db=phishing_detection \
    /backup/mongodb_backup_YYYYMMDD_HHMMSS/phishing_detection
```

## Security

### Network Policies

Network policies restrict traffic between components:
- API can only access MongoDB and Redis
- MongoDB/Redis only accept connections from API
- External HTTPS access allowed for API calls

### Secrets Management

For production, use external secret management:

**AWS Secrets Manager**:
```bash
# Install External Secrets Operator
helm repo add external-secrets https://charts.external-secrets.io
helm install external-secrets external-secrets/external-secrets -n external-secrets-system --create-namespace
```

**HashiCorp Vault**:
```bash
# Install Vault
helm repo add hashicorp https://helm.releases.hashicorp.com
helm install vault hashicorp/vault
```

### RBAC

Service accounts with minimal permissions are configured in `rbac.yaml`.

## Scaling

### Manual Scaling

```bash
# Scale API replicas
kubectl scale deployment phishing-api --replicas=5 -n phishing-detection

# Scale MongoDB (not recommended for stateful sets)
kubectl scale deployment mongodb --replicas=1 -n phishing-detection
```

### Cluster Autoscaling

Enable cluster autoscaler for node-level scaling:

**AWS EKS**:
```bash
kubectl apply -f https://raw.githubusercontent.com/kubernetes/autoscaler/master/cluster-autoscaler/cloudprovider/aws/examples/cluster-autoscaler-autodiscover.yaml
```

## Troubleshooting

### Pods Not Starting

```bash
# Check pod status
kubectl describe pod <pod-name> -n phishing-detection

# Check events
kubectl get events -n phishing-detection --sort-by='.lastTimestamp'

# Check logs
kubectl logs <pod-name> -n phishing-detection
```

### Database Connection Issues

```bash
# Test MongoDB connection
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  mongosh -u admin -p $MONGODB_PASSWORD --authenticationDatabase admin

# Test Redis connection
kubectl exec -it deployment/redis -n phishing-detection -- \
  redis-cli -a $REDIS_PASSWORD ping
```

### Ingress Not Working

```bash
# Check ingress status
kubectl describe ingress phishing-api-ingress -n phishing-detection

# Check ingress controller logs
kubectl logs -n ingress-nginx deployment/ingress-nginx-controller
```

### High Memory Usage

```bash
# Check resource usage
kubectl top pods -n phishing-detection

# Adjust resource limits in deployment files
```

## Maintenance

### Rolling Updates

```bash
# Update API image
kubectl set image deployment/phishing-api api=phishing-detection-api:v2.0.0 -n phishing-detection

# Check rollout status
kubectl rollout status deployment/phishing-api -n phishing-detection

# Rollback if needed
kubectl rollout undo deployment/phishing-api -n phishing-detection
```

### Database Maintenance

```bash
# Compact MongoDB
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  mongosh -u admin -p $MONGODB_PASSWORD --authenticationDatabase admin \
  --eval "db.runCommand({compact: 'url_analyses'})"

# Clear Redis cache
kubectl exec -it deployment/redis -n phishing-detection -- \
  redis-cli -a $REDIS_PASSWORD FLUSHDB
```

## Cleanup

```bash
# Delete all resources
kubectl delete namespace phishing-detection

# Or delete individually
kubectl delete -f .
```

## Production Checklist

- [ ] Update all secrets with strong passwords
- [ ] Configure TLS certificates
- [ ] Set up external secret management
- [ ] Configure backup retention policy
- [ ] Set up monitoring and alerting
- [ ] Configure log aggregation (ELK/CloudWatch)
- [ ] Enable network policies
- [ ] Configure resource quotas
- [ ] Set up disaster recovery plan
- [ ] Document runbooks for common issues
- [ ] Configure auto-scaling policies
- [ ] Set up CI/CD pipeline for deployments
- [ ] Perform load testing
- [ ] Security audit and penetration testing

## Support

For issues or questions:
1. Check logs: `kubectl logs -f deployment/phishing-api -n phishing-detection`
2. Review events: `kubectl get events -n phishing-detection`
3. Check health: `curl http://localhost:8000/api/v1/health`

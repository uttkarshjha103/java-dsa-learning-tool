# Deployment Quick Start Guide

## Overview

This guide provides a simplified, step-by-step procedure to deploy the Phishing Detection System to production. For detailed procedures, see the [Deployment Runbook](runbooks/DEPLOYMENT_RUNBOOK.md).

## Prerequisites

- Kubernetes cluster (v1.24+) with kubectl configured
- Docker images built and pushed to registry
- API keys ready (Gemini, MISP, OTX)
- Domain name configured
- 30-60 minutes for deployment

---

## Quick Deployment (5 Steps)

### Step 1: Prepare Environment (5 minutes)

```bash
# Clone repository
git clone https://github.com/your-org/phishing-detection-system.git
cd phishing-detection-system/k8s

# Generate passwords
export SECRET_KEY=$(openssl rand -hex 32)
export MONGODB_PASSWORD=$(openssl rand -base64 32)
export MONGODB_ROOT_PASSWORD=$(openssl rand -base64 32)
export REDIS_PASSWORD=$(openssl rand -base64 32)

# Set API keys
export GEMINI_API_KEY="your-gemini-api-key"
export MISP_API_KEY="your-misp-api-key"  # Optional
export MISP_URL="https://your-misp-instance.com"  # Optional
export OTX_API_KEY="your-otx-api-key"  # Optional

# Set domain
export API_DOMAIN="api.yourdomain.com"
```

### Step 2: Configure Secrets (2 minutes)

```bash
# Option A: Use interactive script
./update-secrets.sh

# Option B: Manual creation
kubectl create namespace phishing-detection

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
```

### Step 3: Deploy Infrastructure (10 minutes)

```bash
# Deploy all infrastructure components
kubectl apply -f namespace.yaml
kubectl apply -f configmap.yaml
kubectl apply -f persistent-volumes.yaml
kubectl apply -f rbac.yaml

# Deploy databases
kubectl apply -f mongodb-deployment.yaml
kubectl apply -f redis-deployment.yaml

# Wait for databases to be ready
kubectl wait --for=condition=ready pod -l app=mongodb \
  -n phishing-detection --timeout=300s
kubectl wait --for=condition=ready pod -l app=redis \
  -n phishing-detection --timeout=300s

# Verify databases
kubectl get pods -n phishing-detection
```

### Step 4: Deploy Application (5 minutes)

```bash
# Deploy API and supporting resources
kubectl apply -f api-deployment.yaml
kubectl apply -f hpa.yaml
kubectl apply -f network-policy.yaml
kubectl apply -f pod-disruption-budget.yaml
kubectl apply -f cronjob-backup.yaml

# Update ingress with your domain
sed -i "s/phishing-api.yourdomain.com/$API_DOMAIN/g" ingress.yaml
kubectl apply -f ingress.yaml

# Wait for API to be ready
kubectl wait --for=condition=ready pod -l app=phishing-api \
  -n phishing-detection --timeout=300s

# Verify API
kubectl get pods -n phishing-detection
```

### Step 5: Verify Deployment (5 minutes)

```bash
# Run verification script
./verify-deployment.sh

# Or manual verification
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  curl http://localhost:8000/api/v1/health

# Check all pods are running
kubectl get pods -n phishing-detection

# Expected output: All pods should be Running with 1/1 or higher READY
```

---

## Post-Deployment

### Configure DNS

```bash
# Get ingress IP
INGRESS_IP=$(kubectl get ingress phishing-api-ingress -n phishing-detection \
  -o jsonpath='{.status.loadBalancer.ingress[0].ip}')

echo "Configure DNS A record:"
echo "$API_DOMAIN -> $INGRESS_IP"
```

Create DNS A record pointing your domain to the ingress IP.

### Test API

```bash
# Wait for DNS propagation (5-30 minutes)
nslookup $API_DOMAIN

# Test health endpoint
curl https://$API_DOMAIN/api/v1/health

# Expected response:
# {
#   "status": "healthy",
#   "version": "1.0.0",
#   "checks": {
#     "database": "healthy",
#     "cache": "healthy"
#   }
# }
```

### Deploy Monitoring (Optional)

```bash
# Deploy ELK stack
./deploy-elk-stack.sh

# Deploy Prometheus monitoring
kubectl apply -f service-monitor.yaml

# Access Grafana
kubectl port-forward -n monitoring svc/prometheus-grafana 3000:80
# Open http://localhost:3000
```

---

## Common Commands

### View Logs

```bash
# API logs
kubectl logs -f deployment/phishing-api -n phishing-detection

# Database logs
kubectl logs -f deployment/mongodb -n phishing-detection

# All logs
kubectl logs -f -l app=phishing-api -n phishing-detection --all-containers=true
```

### Scale Application

```bash
# Manual scaling
kubectl scale deployment phishing-api --replicas=5 -n phishing-detection

# Check auto-scaling status
kubectl get hpa -n phishing-detection
```

### Restart Services

```bash
# Restart API (zero downtime)
kubectl rollout restart deployment/phishing-api -n phishing-detection

# Restart database (brief downtime)
kubectl rollout restart deployment/mongodb -n phishing-detection
```

### Check Status

```bash
# All resources
kubectl get all -n phishing-detection

# Pods only
kubectl get pods -n phishing-detection

# Services
kubectl get svc -n phishing-detection

# Ingress
kubectl get ingress -n phishing-detection
```

---

## Troubleshooting

### Pods Not Starting

```bash
# Check pod status
kubectl describe pod <pod-name> -n phishing-detection

# Check logs
kubectl logs <pod-name> -n phishing-detection

# Common issues:
# - Missing secrets: Run ./update-secrets.sh
# - Image pull errors: Check image name and registry access
# - Resource constraints: Check node resources
```

### API Not Responding

```bash
# Check if pods are running
kubectl get pods -l app=phishing-api -n phishing-detection

# Test health endpoint locally
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  curl http://localhost:8000/api/v1/health

# Check service endpoints
kubectl get endpoints phishing-api-service -n phishing-detection

# Check ingress
kubectl describe ingress phishing-api-ingress -n phishing-detection
```

### Database Connection Errors

```bash
# Test MongoDB connection
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  mongosh -u admin -p "$MONGODB_PASSWORD" --authenticationDatabase admin \
  --eval "db.adminCommand('ping')"

# Test Redis connection
kubectl exec -it deployment/redis -n phishing-detection -- \
  redis-cli -a "$REDIS_PASSWORD" ping

# Check network policies
kubectl get networkpolicy -n phishing-detection
```

---

## Rollback

If deployment fails:

```bash
# Rollback API deployment
kubectl rollout undo deployment/phishing-api -n phishing-detection

# Or delete everything and start over
kubectl delete namespace phishing-detection
# Then repeat deployment steps
```

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────┐
│                    Ingress                          │
│              (TLS Termination)                      │
└────────────────────┬────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────┐
│              API Service                            │
│         (Load Balanced)                             │
└────────────────────┬────────────────────────────────┘
                     │
        ┌────────────┼────────────┐
        │            │            │
┌───────▼──────┐ ┌──▼──────┐ ┌──▼──────┐
│  API Pod 1   │ │ API Pod 2│ │ API Pod 3│
│  (2 CPU)     │ │ (2 CPU)  │ │ (2 CPU)  │
│  (4 GB RAM)  │ │ (4 GB RAM)│ │ (4 GB RAM)│
└──────┬───────┘ └──┬───────┘ └──┬───────┘
       │            │            │
       └────────────┼────────────┘
                    │
        ┌───────────┴───────────┐
        │                       │
┌───────▼──────┐        ┌──────▼──────┐
│   MongoDB    │        │    Redis    │
│  (50 GB PV)  │        │  (10 GB PV) │
│  (4 GB RAM)  │        │  (2 GB RAM) │
└──────────────┘        └─────────────┘
```

---

## Resource Requirements

### Minimum (Development)

- **Nodes**: 3
- **CPU**: 8 cores total
- **Memory**: 16 GB total
- **Storage**: 100 GB

### Recommended (Production)

- **Nodes**: 5+
- **CPU**: 16+ cores total
- **Memory**: 32+ GB total
- **Storage**: 200+ GB

---

## Next Steps

1. **Configure Monitoring**
   - Set up Prometheus and Grafana
   - Configure alerts
   - Create dashboards

2. **Set Up Backups**
   - Verify automated backups are working
   - Test backup restoration
   - Configure S3 sync

3. **Security Hardening**
   - Review network policies
   - Configure TLS certificates
   - Set up external secret management
   - Enable audit logging

4. **Performance Tuning**
   - Load testing
   - Optimize resource limits
   - Configure caching
   - Database indexing

5. **Documentation**
   - Update runbooks
   - Document custom configurations
   - Create troubleshooting guides

---

## Support

For detailed procedures and troubleshooting:

- [Deployment Runbook](runbooks/DEPLOYMENT_RUNBOOK.md)
- [Operations Runbook](runbooks/OPERATIONS_RUNBOOK.md)
- [Incident Response Runbook](runbooks/INCIDENT_RESPONSE_RUNBOOK.md)
- [Maintenance Runbook](runbooks/MAINTENANCE_RUNBOOK.md)
- [Disaster Recovery](runbooks/DISASTER_RECOVERY.md)

For issues:
- Check logs: `kubectl logs -f deployment/phishing-api -n phishing-detection`
- Check events: `kubectl get events -n phishing-detection --sort-by='.lastTimestamp'`
- Check health: `curl http://localhost:8000/api/v1/health`

---

## Deployment Checklist

- [ ] Prerequisites verified
- [ ] Secrets configured
- [ ] Infrastructure deployed
- [ ] Databases running
- [ ] Application deployed
- [ ] Health checks passing
- [ ] DNS configured
- [ ] API accessible
- [ ] Monitoring deployed
- [ ] Backups configured
- [ ] Documentation updated
- [ ] Stakeholders notified

**Congratulations! Your Phishing Detection System is now deployed.**

# Kubernetes Quick Start Guide

Get the Phishing Detection System running on Kubernetes in minutes!

## Prerequisites

- Kubernetes cluster (v1.24+)
- kubectl configured
- Docker image built: `phishing-detection-api:latest`

## 5-Minute Deployment

### Step 1: Configure Secrets (2 minutes)

Run the interactive secrets configuration script:

```bash
cd k8s
chmod +x *.sh
./update-secrets.sh
```

This will prompt you for:
- Gemini API key (required)
- MISP API key and URL (optional)
- OTX API key (optional)
- Database passwords (auto-generated if not provided)

### Step 2: Deploy Everything (2 minutes)

```bash
./deploy.sh
```

This script will:
1. Create namespace
2. Deploy MongoDB and Redis
3. Deploy the API with 3 replicas
4. Configure autoscaling, ingress, and monitoring
5. Set up automated backups

### Step 3: Verify Deployment (1 minute)

```bash
./verify-deployment.sh
```

This checks:
- All pods are running
- Services are accessible
- Health endpoints respond
- Database connections work

## Access the API

### Local Access (Port Forward)

```bash
kubectl port-forward svc/phishing-api-service 8000:8000 -n phishing-detection
```

Test it:
```bash
curl http://localhost:8000/api/v1/health
```

### External Access (Ingress)

Update your DNS to point to the ingress controller, then access:
```bash
curl https://phishing-api.yourdomain.com/api/v1/health
```

## Common Operations

### View Logs

```bash
# API logs
kubectl logs -f deployment/phishing-api -n phishing-detection

# MongoDB logs
kubectl logs -f deployment/mongodb -n phishing-detection

# Redis logs
kubectl logs -f deployment/redis -n phishing-detection
```

### Scale API

```bash
# Manual scaling
kubectl scale deployment phishing-api --replicas=5 -n phishing-detection

# Auto-scaling is already configured (3-10 replicas)
kubectl get hpa -n phishing-detection
```

### Update API Image

```bash
kubectl set image deployment/phishing-api \
  api=phishing-detection-api:v2.0.0 \
  -n phishing-detection

# Check rollout status
kubectl rollout status deployment/phishing-api -n phishing-detection
```

### Backup Database

```bash
# Manual backup
kubectl create job --from=cronjob/mongodb-backup \
  mongodb-backup-manual -n phishing-detection

# Check backup status
kubectl logs job/mongodb-backup-manual -n phishing-detection
```

### Cleanup

```bash
./cleanup.sh
```

## Troubleshooting

### Pods Not Starting

```bash
# Check pod status
kubectl get pods -n phishing-detection

# Describe problematic pod
kubectl describe pod <pod-name> -n phishing-detection

# Check logs
kubectl logs <pod-name> -n phishing-detection
```

### API Not Responding

```bash
# Check if pods are ready
kubectl get pods -l app=phishing-api -n phishing-detection

# Check health endpoint
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  curl http://localhost:8000/api/v1/health

# Check recent events
kubectl get events -n phishing-detection --sort-by='.lastTimestamp'
```

### Database Connection Issues

```bash
# Test MongoDB
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  mongosh -u admin -p $MONGODB_PASSWORD --authenticationDatabase admin

# Test Redis
kubectl exec -it deployment/redis -n phishing-detection -- \
  redis-cli -a $REDIS_PASSWORD ping
```

## Architecture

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

## Resource Requirements

### Minimum (Development)
- 3 nodes
- 8 CPU cores total
- 16 GB RAM total
- 100 GB storage

### Recommended (Production)
- 5+ nodes
- 16+ CPU cores total
- 32+ GB RAM total
- 200+ GB storage

## Next Steps

1. **Configure Monitoring**: Set up Prometheus and Grafana
2. **Set up Alerts**: Configure PagerDuty or Slack alerts
3. **Enable Backups**: Verify automated backups are working
4. **Load Testing**: Test with realistic traffic patterns
5. **Security Audit**: Review network policies and RBAC

## Support

For detailed documentation, see:
- [README.md](README.md) - Complete deployment guide
- [Kubernetes Documentation](https://kubernetes.io/docs/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)

## Files Overview

| File | Purpose |
|------|---------|
| `namespace.yaml` | Creates isolated namespace |
| `configmap.yaml` | Non-sensitive configuration |
| `secrets.yaml` | Sensitive credentials (template) |
| `persistent-volumes.yaml` | Storage for databases |
| `mongodb-deployment.yaml` | MongoDB database |
| `redis-deployment.yaml` | Redis cache |
| `api-deployment.yaml` | FastAPI backend |
| `hpa.yaml` | Auto-scaling configuration |
| `ingress.yaml` | External access |
| `network-policy.yaml` | Network security |
| `service-monitor.yaml` | Prometheus monitoring |
| `pod-disruption-budget.yaml` | High availability |
| `rbac.yaml` | Access control |
| `cronjob-backup.yaml` | Automated backups |
| `deploy.sh` | Automated deployment |
| `cleanup.sh` | Remove all resources |
| `update-secrets.sh` | Configure secrets |
| `verify-deployment.sh` | Health checks |

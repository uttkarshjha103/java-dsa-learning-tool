# Health Checks & Auto-Scaling Quick Reference

## Health Check Endpoints

| Endpoint | Purpose | Used By | Response Time Target |
|----------|---------|---------|---------------------|
| `GET /api/v1/health` | Liveness probe | Kubernetes | < 100ms |
| `GET /api/v1/health/ready` | Readiness probe | Kubernetes | < 100ms |
| `GET /api/v1/health/startup` | Startup probe | Kubernetes | < 100ms |
| `GET /api/v1/health/deep` | Monitoring | Dashboards | < 500ms |

## Quick Health Check

```bash
# Check overall health
curl http://localhost:8000/api/v1/health

# Check readiness
curl http://localhost:8000/api/v1/health/ready

# Check startup status
curl http://localhost:8000/api/v1/health/startup

# Deep health check
curl http://localhost:8000/api/v1/health/deep
```

## Kubernetes Commands

### Check Pod Health

```bash
# Get pod status
kubectl get pods -n phishing-detection -l app=phishing-api

# Describe pod (includes probe status)
kubectl describe pod -n phishing-detection phishing-api-xxx

# Check pod logs
kubectl logs -n phishing-detection phishing-api-xxx --tail=100

# Follow logs
kubectl logs -n phishing-detection phishing-api-xxx -f
```

### Check HPA Status

```bash
# Get HPA status
kubectl get hpa -n phishing-detection

# Describe HPA (includes events)
kubectl describe hpa -n phishing-detection phishing-api-hpa

# Watch HPA in real-time
kubectl get hpa -n phishing-detection phishing-api-hpa -w

# Get HPA YAML
kubectl get hpa -n phishing-detection phishing-api-hpa -o yaml
```

### Check Resource Usage

```bash
# Pod resource usage
kubectl top pods -n phishing-detection

# Node resource usage
kubectl top nodes

# Get pod metrics
kubectl get --raw /apis/metrics.k8s.io/v1beta1/namespaces/phishing-detection/pods
```

### Check Events

```bash
# All events in namespace
kubectl get events -n phishing-detection --sort-by='.lastTimestamp'

# HPA events only
kubectl get events -n phishing-detection --field-selector involvedObject.name=phishing-api-hpa

# Pod events only
kubectl get events -n phishing-detection --field-selector involvedObject.name=phishing-api-xxx
```

## Common Issues & Solutions

### Issue: Liveness Probe Failing

**Symptoms**: Pods restarting frequently

**Quick Check**:
```bash
kubectl describe pod -n phishing-detection phishing-api-xxx | grep -A 10 "Liveness"
kubectl logs -n phishing-detection phishing-api-xxx --previous
```

**Solutions**:
1. Check if database is accessible
2. Increase `initialDelaySeconds` if startup is slow
3. Increase `timeoutSeconds` if health check is slow
4. Check application logs for errors

### Issue: Readiness Probe Failing

**Symptoms**: Pod not receiving traffic, service unavailable

**Quick Check**:
```bash
kubectl describe pod -n phishing-detection phishing-api-xxx | grep -A 10 "Readiness"
curl http://pod-ip:8000/api/v1/health/ready
```

**Solutions**:
1. Check database connectivity
2. Verify response time < 100ms
3. Check application initialization
4. Review readiness criteria

### Issue: Not Scaling Up

**Symptoms**: High CPU/memory but no new pods

**Quick Check**:
```bash
kubectl describe hpa -n phishing-detection phishing-api-hpa
kubectl top pods -n phishing-detection
```

**Solutions**:
1. Check if at max replicas (20)
2. Verify metrics server is running: `kubectl get deployment metrics-server -n kube-system`
3. Check resource requests are set
4. Review HPA events for errors

### Issue: Not Scaling Down

**Symptoms**: Low CPU/memory but pods not decreasing

**Quick Check**:
```bash
kubectl describe hpa -n phishing-detection phishing-api-hpa | grep -A 5 "Conditions"
```

**Solutions**:
1. Wait for stabilization window (5 minutes)
2. Check if at min replicas (3)
3. Verify metrics are below threshold
4. Review scale-down policies

### Issue: Flapping (Rapid Scaling)

**Symptoms**: Frequent scale up/down events

**Quick Check**:
```bash
kubectl get events -n phishing-detection --field-selector involvedObject.name=phishing-api-hpa | tail -20
```

**Solutions**:
1. Increase stabilization window
2. Adjust CPU/memory thresholds
3. Add custom metrics for better stability
4. Review traffic patterns

## Auto-Scaling Configuration

### Current Settings

| Parameter | Value | Description |
|-----------|-------|-------------|
| Min Replicas | 3 | Minimum pods |
| Max Replicas | 20 | Maximum pods |
| CPU Target | 70% | Target CPU utilization |
| Memory Target | 80% | Target memory utilization |
| Scale-Up Window | 0s | Immediate scale-up |
| Scale-Down Window | 300s | 5-minute stabilization |

### Scaling Behavior

**Scale-Up**:
- Max increase: 100% or 4 pods (whichever is larger)
- Evaluation period: 30 seconds
- No stabilization window (immediate)

**Scale-Down**:
- Max decrease: 50% or 2 pods (whichever is smaller)
- Evaluation period: 60 seconds
- Stabilization window: 5 minutes

## Resource Limits

### Per Pod

```yaml
requests:
  cpu: 1000m (1 core)
  memory: 2Gi
limits:
  cpu: 2000m (2 cores)
  memory: 4Gi
```

### Cluster Capacity

- **Min capacity**: 3 pods = 3 cores, 6Gi memory
- **Max capacity**: 20 pods = 20 cores, 40Gi memory
- **Typical**: 5-10 pods = 5-10 cores, 10-20Gi memory

## Monitoring Queries

### Prometheus Queries

```promql
# Health status
phishing_api_health_status{service="phishing-detection-api"}

# Component health
phishing_api_component_health{component="database"}

# Current replicas
kube_deployment_status_replicas{deployment="phishing-api"}

# CPU utilization
rate(container_cpu_usage_seconds_total{pod=~"phishing-api-.*"}[5m]) * 100

# Memory utilization
container_memory_usage_bytes{pod=~"phishing-api-.*"} / container_spec_memory_limit_bytes{pod=~"phishing-api-.*"} * 100

# Pod restarts
kube_pod_container_status_restarts_total{pod=~"phishing-api-.*"}
```

## Alert Thresholds

| Metric | Warning | Critical | Action |
|--------|---------|----------|--------|
| Health Check Failures | > 1% | > 5% | Check logs, restart pods |
| Response Time | > 200ms | > 500ms | Scale up, optimize code |
| Pod Restarts | > 3/hour | > 10/hour | Investigate crashes |
| CPU Usage | > 80% | > 90% | Scale up, optimize |
| Memory Usage | > 85% | > 95% | Scale up, check leaks |
| Scaling Events | > 10/10min | > 20/10min | Tune HPA, check traffic |

## Testing Health Checks

### Manual Testing

```bash
# Test liveness probe
kubectl exec -n phishing-detection phishing-api-xxx -- \
  curl -f http://localhost:8000/api/v1/health || echo "Liveness failed"

# Test readiness probe
kubectl exec -n phishing-detection phishing-api-xxx -- \
  curl -f http://localhost:8000/api/v1/health/ready || echo "Readiness failed"

# Test startup probe
kubectl exec -n phishing-detection phishing-api-xxx -- \
  curl -f http://localhost:8000/api/v1/health/startup || echo "Startup failed"
```

### Load Testing

```bash
# Generate load to trigger scaling
kubectl run -n phishing-detection load-generator --image=busybox --restart=Never -- \
  /bin/sh -c "while true; do wget -q -O- http://phishing-api-service:8000/api/v1/health; done"

# Watch scaling
kubectl get hpa -n phishing-detection phishing-api-hpa -w

# Clean up
kubectl delete pod -n phishing-detection load-generator
```

## Emergency Procedures

### Force Pod Restart

```bash
# Delete specific pod (will be recreated)
kubectl delete pod -n phishing-detection phishing-api-xxx

# Restart all pods (rolling restart)
kubectl rollout restart deployment -n phishing-detection phishing-api
```

### Disable Auto-Scaling

```bash
# Scale to fixed number of replicas
kubectl scale deployment -n phishing-detection phishing-api --replicas=5

# Delete HPA (prevents auto-scaling)
kubectl delete hpa -n phishing-detection phishing-api-hpa
```

### Force Scale Up/Down

```bash
# Manual scale up
kubectl scale deployment -n phishing-detection phishing-api --replicas=10

# Manual scale down
kubectl scale deployment -n phishing-detection phishing-api --replicas=3
```

## Performance Targets

| Metric | Target | Measurement |
|--------|--------|-------------|
| Uptime | 99.9% | Monthly |
| Failure Detection | < 30s | Per incident |
| Recovery Time | < 2min | Per incident |
| Scale-Up Time | < 2min | Per event |
| Health Check Response | < 100ms | p95 |
| Request Processing | 1000 req/s | Sustained |
| Concurrent Users | 10,000 | Peak |

## Useful Links

- [Full Documentation](./HEALTH_CHECKS_AUTOSCALING.md)
- [Kubernetes Probes](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/)
- [HPA Documentation](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/)
- [Metrics Server](https://github.com/kubernetes-sigs/metrics-server)

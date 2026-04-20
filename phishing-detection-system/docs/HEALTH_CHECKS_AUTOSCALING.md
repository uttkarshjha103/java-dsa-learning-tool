# Health Checks and Auto-Scaling Guide

## Overview

This document describes the comprehensive health check system and auto-scaling configuration for the Phishing Detection System. The system implements multiple health check endpoints for Kubernetes probes and provides intelligent auto-scaling based on resource utilization.

## Health Check Endpoints

### 1. Liveness Probe (`GET /api/v1/health`)

**Purpose**: Determines if the service is running and should be restarted if unhealthy.

**Response Codes**:
- `200 OK`: Service is healthy and running
- `503 Service Unavailable`: Service is unhealthy and should be restarted

**Response Format**:
```json
{
  "status": "healthy|unhealthy",
  "service": "phishing-detection-api",
  "version": "0.1.0",
  "timestamp": "2024-01-15T10:30:00Z",
  "uptime_seconds": 3600,
  "all_components_healthy": true,
  "components": {
    "database": {
      "name": "database",
      "healthy": true,
      "message": "MongoDB connected and responding",
      "response_time_ms": 15.2,
      "timestamp": "2024-01-15T10:30:00Z",
      "details": {
        "connections": 5,
        "uptime_seconds": 86400,
        "version": "6.0.0"
      }
    },
    "redis": {
      "name": "redis",
      "healthy": true,
      "message": "Redis connected and responding",
      "response_time_ms": 2.5,
      "timestamp": "2024-01-15T10:30:00Z",
      "details": {
        "connected_clients": 10,
        "used_memory_human": "256M",
        "uptime_in_seconds": 86400,
        "version": "7.0.0"
      }
    },
    "external_apis": {
      "name": "external_apis",
      "healthy": true,
      "message": "External APIs configured",
      "response_time_ms": 1.0,
      "timestamp": "2024-01-15T10:30:00Z",
      "details": {
        "gemini_configured": true,
        "misp_configured": true,
        "otx_configured": true
      }
    },
    "system_resources": {
      "name": "system_resources",
      "healthy": true,
      "message": "System resources normal",
      "response_time_ms": 5.0,
      "timestamp": "2024-01-15T10:30:00Z",
      "details": {
        "cpu_percent": 45.2,
        "memory_percent": 62.5,
        "memory_available_mb": 1024,
        "disk_percent": 35.0,
        "disk_free_gb": 50.5
      }
    }
  }
}
```

**Kubernetes Configuration**:
```yaml
livenessProbe:
  httpGet:
    path: /api/v1/health
    port: 8000
  initialDelaySeconds: 60
  periodSeconds: 30
  timeoutSeconds: 10
  failureThreshold: 3
```

**Health Criteria**:
- Database is responding (even if slow)
- Redis is responding (even if slow)
- Service process is running

### 2. Readiness Probe (`GET /api/v1/health/ready`)

**Purpose**: Determines if the service is ready to accept traffic.

**Response Codes**:
- `200 OK`: Service is ready to accept traffic
- `503 Service Unavailable`: Service is not ready

**Response Format**:
```json
{
  "status": "ready|not_ready",
  "service": "phishing-detection-api",
  "timestamp": "2024-01-15T10:30:00Z",
  "response_times_acceptable": true,
  "components": {
    // Same component structure as liveness probe
  }
}
```

**Kubernetes Configuration**:
```yaml
readinessProbe:
  httpGet:
    path: /api/v1/health/ready
    port: 8000
  initialDelaySeconds: 30
  periodSeconds: 10
  timeoutSeconds: 5
  failureThreshold: 3
```

**Readiness Criteria**:
- Database is healthy
- Database response time < 100ms
- Service is fully initialized

### 3. Startup Probe (`GET /api/v1/health/startup`)

**Purpose**: Determines if the service has finished initialization.

**Response Codes**:
- `200 OK`: Service has started successfully
- `503 Service Unavailable`: Service is still starting

**Response Format**:
```json
{
  "status": "started|starting",
  "service": "phishing-detection-api",
  "timestamp": "2024-01-15T10:30:00Z",
  "startup_duration_seconds": 45.2,
  "components": {
    // Same component structure as liveness probe
  }
}
```

**Kubernetes Configuration**:
```yaml
startupProbe:
  httpGet:
    path: /api/v1/health/startup
    port: 8000
  initialDelaySeconds: 10
  periodSeconds: 10
  timeoutSeconds: 5
  failureThreshold: 30
```

**Startup Criteria**:
- Database is connected and healthy
- Redis is connected and healthy
- All critical services are initialized

### 4. Deep Health Check (`GET /api/v1/health/deep`)

**Purpose**: Provides comprehensive health diagnostics for monitoring dashboards.

**Response Codes**:
- `200 OK`: Always returns 200 (for monitoring purposes)

**Response Format**:
```json
{
  "status": "healthy|degraded|unhealthy",
  "health_score": 100,
  "service": "phishing-detection-api",
  "version": "0.1.0",
  "timestamp": "2024-01-15T10:30:00Z",
  "uptime_seconds": 3600,
  "average_response_time_ms": 5.7,
  "components": {
    // Detailed component information
  },
  "summary": {
    "total_components": 4,
    "healthy_components": 4,
    "unhealthy_components": 0
  }
}
```

**Use Cases**:
- Monitoring dashboards (Grafana, Datadog)
- Debugging and troubleshooting
- Health score tracking over time
- Not used by Kubernetes probes (higher overhead)

## Component Health Checks

### Database (MongoDB)

**Checks Performed**:
- Connection availability
- Ping/command execution
- Server status retrieval
- Connection count monitoring

**Health Criteria**:
- MongoDB responds to commands
- Response time is reasonable
- Connection pool is not exhausted

**Failure Scenarios**:
- Connection timeout
- Authentication failure
- Network issues
- Database overload

### Redis Cache

**Checks Performed**:
- Connection availability
- PING command execution
- Redis INFO retrieval
- Memory usage monitoring

**Health Criteria**:
- Redis responds to PING
- Response time < 100ms
- Memory usage is acceptable

**Failure Scenarios**:
- Connection timeout
- Redis server down
- Memory exhaustion
- Network issues

### External APIs

**Checks Performed**:
- API key configuration validation
- Gemini API availability
- MISP API availability
- OTX API availability

**Health Criteria**:
- At least one external API is configured
- API keys are present

**Failure Scenarios**:
- Missing API keys
- Configuration errors

### System Resources

**Checks Performed**:
- CPU utilization monitoring
- Memory usage monitoring
- Disk space monitoring

**Health Criteria**:
- CPU usage < 90%
- Memory usage < 90%
- Disk usage < 90%

**Failure Scenarios**:
- High CPU load
- Memory exhaustion
- Disk space full

## Auto-Scaling Configuration

### Horizontal Pod Autoscaler (HPA)

The system uses Kubernetes HPA v2 for intelligent auto-scaling based on multiple metrics.

**Configuration**:
```yaml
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
  minReplicas: 3
  maxReplicas: 20
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
```

### Scaling Metrics

#### 1. CPU-Based Scaling

**Target**: 70% average CPU utilization

**Behavior**:
- Scale up when CPU > 70%
- Scale down when CPU < 70%
- Prevents over-provisioning while maintaining performance

**Example**:
- Current: 3 replicas at 80% CPU
- Action: Scale up to 4 replicas
- Result: ~60% CPU per replica

#### 2. Memory-Based Scaling

**Target**: 80% average memory utilization

**Behavior**:
- Scale up when memory > 80%
- Scale down when memory < 80%
- Prevents OOM kills

**Example**:
- Current: 3 replicas at 85% memory
- Action: Scale up to 4 replicas
- Result: ~64% memory per replica

#### 3. Custom Metrics (Optional)

**Available Metrics** (requires custom metrics API):
- `http_requests_per_second`: Request rate per pod
- `response_time_ms`: Average response time

**Configuration** (uncomment in HPA):
```yaml
- type: Pods
  pods:
    metric:
      name: http_requests_per_second
    target:
      type: AverageValue
      averageValue: "100"
- type: Pods
  pods:
    metric:
      name: response_time_ms
    target:
      type: AverageValue
      averageValue: "100"
```

### Scaling Behavior

#### Scale-Up Policy

**Configuration**:
```yaml
scaleUp:
  stabilizationWindowSeconds: 0
  policies:
  - type: Percent
    value: 100
    periodSeconds: 30
  - type: Pods
    value: 4
    periodSeconds: 30
  selectPolicy: Max
```

**Behavior**:
- **Immediate response**: No stabilization window (0 seconds)
- **Aggressive scaling**: Up to 100% increase or 4 pods, whichever is larger
- **Fast reaction**: Evaluates every 30 seconds
- **Use case**: Handle sudden traffic spikes quickly

**Example Scenarios**:
- 3 replicas → 6 replicas (100% increase)
- 10 replicas → 14 replicas (4 pods, since 100% would be 10)
- 20 replicas → 20 replicas (at max, no scaling)

#### Scale-Down Policy

**Configuration**:
```yaml
scaleDown:
  stabilizationWindowSeconds: 300
  policies:
  - type: Percent
    value: 50
    periodSeconds: 60
  - type: Pods
    value: 2
    periodSeconds: 60
  selectPolicy: Min
```

**Behavior**:
- **Stabilization**: 5-minute window to prevent flapping
- **Conservative scaling**: At most 50% decrease or 2 pods, whichever is smaller
- **Gradual reduction**: Evaluates every 60 seconds
- **Use case**: Prevent premature scale-down during traffic fluctuations

**Example Scenarios**:
- 10 replicas → 8 replicas (2 pods, since 50% would be 5)
- 4 replicas → 3 replicas (1 pod, since 50% would be 2)
- 3 replicas → 3 replicas (at min, no scaling)

### Replica Configuration

**Minimum Replicas**: 3
- Ensures high availability
- Provides redundancy during failures
- Maintains performance during scale-down

**Maximum Replicas**: 20
- Prevents runaway scaling
- Controls infrastructure costs
- Matches expected peak load (10,000 concurrent users)

**Resource Requests/Limits**:
```yaml
resources:
  requests:
    cpu: "1000m"
    memory: "2Gi"
  limits:
    cpu: "2000m"
    memory: "4Gi"
```

## Monitoring and Alerting

### Key Metrics to Monitor

1. **Health Check Success Rate**
   - Target: > 99.9%
   - Alert: < 99% over 5 minutes

2. **Health Check Response Time**
   - Target: < 100ms
   - Alert: > 500ms over 5 minutes

3. **Pod Restart Count**
   - Target: 0 restarts
   - Alert: > 3 restarts in 1 hour

4. **HPA Scaling Events**
   - Monitor: Scale-up/down frequency
   - Alert: > 10 scaling events in 10 minutes (flapping)

5. **Resource Utilization**
   - CPU: Target 60-80%
   - Memory: Target 70-85%
   - Alert: > 90% for 5 minutes

### Grafana Dashboard Queries

**Health Status**:
```promql
# Overall health status
phishing_api_health_status{service="phishing-detection-api"}

# Component health
phishing_api_component_health{component="database"}
phishing_api_component_health{component="redis"}

# Health check response time
histogram_quantile(0.95, phishing_api_health_check_duration_seconds)
```

**Auto-Scaling Metrics**:
```promql
# Current replica count
kube_deployment_status_replicas{deployment="phishing-api"}

# Desired replica count
kube_horizontalpodautoscaler_status_desired_replicas{horizontalpodautoscaler="phishing-api-hpa"}

# CPU utilization
rate(container_cpu_usage_seconds_total{pod=~"phishing-api-.*"}[5m])

# Memory utilization
container_memory_usage_bytes{pod=~"phishing-api-.*"}
```

## Troubleshooting

### Health Check Failures

#### Database Unhealthy

**Symptoms**:
- Liveness probe failing
- Database component shows unhealthy
- Connection timeout errors

**Diagnosis**:
```bash
# Check MongoDB pod status
kubectl get pods -n phishing-detection -l app=mongodb

# Check MongoDB logs
kubectl logs -n phishing-detection -l app=mongodb --tail=100

# Test database connection
kubectl exec -n phishing-detection -it phishing-api-xxx -- \
  python -c "from app.core.config import get_mongodb; import asyncio; asyncio.run(get_mongodb().health_check())"
```

**Solutions**:
1. Restart MongoDB pod if crashed
2. Check MongoDB resource limits
3. Verify network connectivity
4. Check authentication credentials

#### Redis Unhealthy

**Symptoms**:
- Readiness probe failing
- Redis component shows unhealthy
- Cache operations failing

**Diagnosis**:
```bash
# Check Redis pod status
kubectl get pods -n phishing-detection -l app=redis

# Check Redis logs
kubectl logs -n phishing-detection -l app=redis --tail=100

# Test Redis connection
kubectl exec -n phishing-detection -it redis-xxx -- redis-cli PING
```

**Solutions**:
1. Restart Redis pod if crashed
2. Check Redis memory limits
3. Verify network connectivity
4. Check Redis password configuration

#### High Resource Usage

**Symptoms**:
- System resources component unhealthy
- CPU/Memory > 90%
- Slow response times

**Diagnosis**:
```bash
# Check pod resource usage
kubectl top pods -n phishing-detection

# Check HPA status
kubectl get hpa -n phishing-detection phishing-api-hpa

# Check pod events
kubectl describe pod -n phishing-detection phishing-api-xxx
```

**Solutions**:
1. Verify HPA is scaling properly
2. Increase resource limits if needed
3. Optimize application code
4. Check for memory leaks

### Auto-Scaling Issues

#### Not Scaling Up

**Symptoms**:
- High CPU/memory but no scale-up
- Slow response times
- Request timeouts

**Diagnosis**:
```bash
# Check HPA status
kubectl describe hpa -n phishing-detection phishing-api-hpa

# Check metrics server
kubectl top nodes
kubectl top pods -n phishing-detection

# Check HPA events
kubectl get events -n phishing-detection --field-selector involvedObject.name=phishing-api-hpa
```

**Solutions**:
1. Verify metrics server is running
2. Check if at max replicas
3. Verify resource requests are set
4. Check HPA configuration

#### Flapping (Rapid Scale Up/Down)

**Symptoms**:
- Frequent scaling events
- Unstable replica count
- Performance fluctuations

**Diagnosis**:
```bash
# Check scaling events
kubectl get events -n phishing-detection --field-selector involvedObject.name=phishing-api-hpa

# Monitor HPA status
kubectl get hpa -n phishing-detection phishing-api-hpa -w
```

**Solutions**:
1. Increase stabilization window
2. Adjust scaling thresholds
3. Review traffic patterns
4. Consider custom metrics

#### Slow Scale-Down

**Symptoms**:
- Replicas not decreasing after load drop
- Over-provisioned resources
- High costs

**Diagnosis**:
```bash
# Check HPA behavior
kubectl describe hpa -n phishing-detection phishing-api-hpa

# Check current metrics
kubectl get hpa -n phishing-detection phishing-api-hpa -o yaml
```

**Solutions**:
1. Verify stabilization window (5 minutes is normal)
2. Check if metrics are still above threshold
3. Review scale-down policies
4. Wait for stabilization period

## Best Practices

### Health Check Configuration

1. **Use Separate Endpoints**: Different endpoints for liveness, readiness, and startup
2. **Set Appropriate Timeouts**: Balance between false positives and real failures
3. **Configure Failure Thresholds**: Allow for transient failures (3 failures is typical)
4. **Monitor Response Times**: Track health check latency over time
5. **Test Failure Scenarios**: Regularly test pod restarts and failovers

### Auto-Scaling Configuration

1. **Set Realistic Targets**: Based on actual load testing (70% CPU, 80% memory)
2. **Use Multiple Metrics**: Combine CPU, memory, and custom metrics
3. **Configure Min/Max Replicas**: Based on expected traffic patterns
4. **Tune Scaling Policies**: Balance responsiveness with stability
5. **Monitor Scaling Events**: Track and analyze scaling patterns

### Resource Management

1. **Set Resource Requests**: Ensure scheduler can place pods appropriately
2. **Set Resource Limits**: Prevent resource exhaustion
3. **Use Pod Disruption Budgets**: Maintain availability during updates
4. **Configure Pod Priority**: Ensure critical pods are scheduled first
5. **Monitor Resource Usage**: Track actual vs requested resources

## Performance Targets

### Health Check Performance

- **Liveness Probe**: < 100ms response time
- **Readiness Probe**: < 100ms response time
- **Startup Probe**: < 100ms response time
- **Deep Health Check**: < 500ms response time

### Availability Targets

- **Uptime**: 99.9% (NFR3)
- **Failure Detection**: < 30 seconds (NFR3)
- **Recovery Time**: < 2 minutes (automatic restart)
- **Zero-Downtime Deployments**: Rolling updates with readiness probes

### Scaling Performance

- **Scale-Up Time**: < 2 minutes (pod startup + readiness)
- **Scale-Down Time**: 5-10 minutes (stabilization + graceful shutdown)
- **Traffic Handling**: 10,000 concurrent users (NFR1)
- **Request Processing**: 1,000 URLs per second (NFR1)

## References

- [Kubernetes Liveness, Readiness, and Startup Probes](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/)
- [Kubernetes Horizontal Pod Autoscaler](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/)
- [HPA Walkthrough](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale-walkthrough/)
- [Custom Metrics API](https://github.com/kubernetes-sigs/custom-metrics-apiserver)

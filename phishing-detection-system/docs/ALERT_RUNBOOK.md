# Alert Runbook

## Overview

This runbook provides step-by-step instructions for responding to alerts from the Phishing Detection System. Each alert includes symptoms, impact, investigation steps, and resolution procedures.

## Alert Severity Levels

- **Critical**: Immediate action required, system is down or severely degraded
- **Warning**: Action required soon, system is degraded but functional
- **Info**: Informational, no immediate action required

## Critical Alerts

### PhishingAPIDown

**Severity**: Critical

**Description**: Phishing API is unreachable

**Symptoms**:
- API health check failing
- No metrics being scraped
- Users unable to access API

**Impact**:
- Complete service outage
- No phishing detection available
- Users cannot submit URLs for analysis

**Investigation**:

1. Check pod status:
   ```bash
   kubectl get pods -n phishing-detection | grep phishing-api
   ```

2. Check pod logs:
   ```bash
   kubectl logs -n phishing-detection deployment/phishing-api --tail=100
   ```

3. Check recent events:
   ```bash
   kubectl get events -n phishing-detection --sort-by='.lastTimestamp' | grep phishing-api
   ```

4. Check resource usage:
   ```bash
   kubectl top pods -n phishing-detection | grep phishing-api
   ```

**Resolution**:

1. If pod is CrashLoopBackOff:
   ```bash
   # Check logs for error
   kubectl logs -n phishing-detection deployment/phishing-api --previous
   
   # Common issues:
   # - Database connection failure
   # - Redis connection failure
   # - Configuration error
   # - Out of memory
   ```

2. If pod is Pending:
   ```bash
   # Check node resources
   kubectl describe pod -n phishing-detection <pod-name>
   
   # Scale down if needed
   kubectl scale deployment phishing-api -n phishing-detection --replicas=1
   ```

3. If pod is Running but unhealthy:
   ```bash
   # Restart deployment
   kubectl rollout restart deployment/phishing-api -n phishing-detection
   ```

4. If database is down:
   ```bash
   # Check MongoDB status
   kubectl get pods -n phishing-detection | grep mongodb
   kubectl logs -n phishing-detection deployment/mongodb
   ```

**Escalation**: If issue persists after 15 minutes, escalate to platform team

---

### CriticalAPIResponseTime

**Severity**: Critical

**Description**: 95th percentile response time exceeds 1 second

**Symptoms**:
- Slow API responses
- User complaints about performance
- Increased timeout errors

**Impact**:
- Poor user experience
- Potential timeout failures
- SLA violation

**Investigation**:

1. Check current response times:
   ```bash
   # Port-forward to Prometheus
   kubectl port-forward -n phishing-detection svc/prometheus 9090:9090
   
   # Query: histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))
   ```

2. Identify slow endpoints:
   ```promql
   topk(5, histogram_quantile(0.95, sum(rate(http_request_duration_seconds_bucket[5m])) by (le, endpoint)))
   ```

3. Check resource usage:
   ```bash
   kubectl top pods -n phishing-detection
   ```

4. Check external API latency:
   ```promql
   histogram_quantile(0.95, sum(rate(external_api_call_duration_seconds_bucket[5m])) by (le, api_name))
   ```

**Resolution**:

1. If CPU/memory is high:
   ```bash
   # Scale up replicas
   kubectl scale deployment phishing-api -n phishing-detection --replicas=5
   ```

2. If external API is slow:
   ```bash
   # Check external API status
   # Consider implementing circuit breaker
   # Increase timeout if needed
   ```

3. If database queries are slow:
   ```bash
   # Check MongoDB slow queries
   kubectl exec -n phishing-detection deployment/mongodb -- mongo --eval "db.currentOp()"
   
   # Check indexes
   # Optimize queries
   ```

4. If cache hit rate is low:
   ```promql
   sum(rate(cache_hits_total[5m])) / sum(rate(cache_requests_total[5m]))
   ```
   - Increase cache TTL
   - Warm up cache
   - Check Redis memory

**Escalation**: If response time doesn't improve within 30 minutes, escalate to engineering team

---

### HighErrorRate

**Severity**: Critical

**Description**: Error rate exceeds 1%

**Symptoms**:
- Increased 5xx responses
- Error logs in application
- User reports of failures

**Impact**:
- Service degradation
- Failed detection requests
- User frustration

**Investigation**:

1. Check error rate:
   ```promql
   sum(rate(http_requests_total{status=~"5.."}[5m])) / sum(rate(http_requests_total[5m]))
   ```

2. Identify error types:
   ```promql
   topk(5, sum(rate(phishing_api_errors_total[5m])) by (error_type))
   ```

3. Check affected endpoints:
   ```promql
   sum(rate(http_requests_total{status=~"5.."}[5m])) by (endpoint)
   ```

4. Check application logs:
   ```bash
   kubectl logs -n phishing-detection deployment/phishing-api --tail=100 | grep ERROR
   ```

**Resolution**:

1. If database errors:
   ```bash
   # Check MongoDB connection
   kubectl exec -n phishing-detection deployment/mongodb -- mongo --eval "db.serverStatus()"
   
   # Check connection pool
   # Restart if needed
   ```

2. If external API errors:
   ```bash
   # Check API status pages
   # Implement fallback logic
   # Enable circuit breaker
   ```

3. If application errors:
   ```bash
   # Check recent deployments
   kubectl rollout history deployment/phishing-api -n phishing-detection
   
   # Rollback if needed
   kubectl rollout undo deployment/phishing-api -n phishing-detection
   ```

4. If memory errors (OOM):
   ```bash
   # Increase memory limits
   kubectl set resources deployment phishing-api -n phishing-detection --limits=memory=4Gi
   ```

**Escalation**: If error rate doesn't decrease within 15 minutes, escalate to engineering team

---

### MongoDBDown

**Severity**: Critical

**Description**: MongoDB is unreachable

**Symptoms**:
- Database connection errors
- API returning 500 errors
- No data persistence

**Impact**:
- Complete service outage
- Data loss risk
- No historical data access

**Investigation**:

1. Check MongoDB pod status:
   ```bash
   kubectl get pods -n phishing-detection | grep mongodb
   ```

2. Check MongoDB logs:
   ```bash
   kubectl logs -n phishing-detection deployment/mongodb --tail=100
   ```

3. Check MongoDB service:
   ```bash
   kubectl get svc -n phishing-detection | grep mongodb
   ```

4. Check persistent volume:
   ```bash
   kubectl get pvc -n phishing-detection | grep mongodb
   ```

**Resolution**:

1. If pod is down:
   ```bash
   # Restart MongoDB
   kubectl rollout restart deployment/mongodb -n phishing-detection
   ```

2. If persistent volume issue:
   ```bash
   # Check PVC status
   kubectl describe pvc mongodb-storage -n phishing-detection
   
   # Check node disk space
   kubectl get nodes
   kubectl describe node <node-name>
   ```

3. If configuration issue:
   ```bash
   # Check MongoDB configuration
   kubectl get configmap -n phishing-detection | grep mongodb
   kubectl describe configmap mongodb-config -n phishing-detection
   ```

4. If data corruption:
   ```bash
   # Restore from backup
   # See backup procedures in MONITORING_AND_ALERTING.md
   ```

**Escalation**: If MongoDB doesn't recover within 10 minutes, escalate to database team

---

### RedisDown

**Severity**: Critical

**Description**: Redis is unreachable

**Symptoms**:
- Cache errors
- Increased database load
- Slower response times

**Impact**:
- Degraded performance
- Increased database load
- No caching available

**Investigation**:

1. Check Redis pod status:
   ```bash
   kubectl get pods -n phishing-detection | grep redis
   ```

2. Check Redis logs:
   ```bash
   kubectl logs -n phishing-detection deployment/redis --tail=100
   ```

3. Check Redis service:
   ```bash
   kubectl get svc -n phishing-detection | grep redis
   ```

**Resolution**:

1. If pod is down:
   ```bash
   # Restart Redis
   kubectl rollout restart deployment/redis -n phishing-detection
   ```

2. If memory issue:
   ```bash
   # Check Redis memory usage
   kubectl exec -n phishing-detection deployment/redis -- redis-cli INFO memory
   
   # Increase memory limit if needed
   kubectl set resources deployment redis -n phishing-detection --limits=memory=2Gi
   ```

3. If configuration issue:
   ```bash
   # Check Redis configuration
   kubectl exec -n phishing-detection deployment/redis -- redis-cli CONFIG GET '*'
   ```

**Escalation**: If Redis doesn't recover within 10 minutes, escalate to platform team

---

### DatabaseConnectionFailures

**Severity**: Critical

**Description**: Database connection errors detected

**Symptoms**:
- Connection timeout errors
- Connection pool exhausted
- Intermittent database errors

**Impact**:
- Service instability
- Failed requests
- Data inconsistency risk

**Investigation**:

1. Check connection errors:
   ```promql
   rate(db_errors_total{error_type="ConnectionError"}[5m])
   ```

2. Check MongoDB status:
   ```bash
   kubectl exec -n phishing-detection deployment/mongodb -- mongo --eval "db.serverStatus().connections"
   ```

3. Check application connection pool:
   ```bash
   kubectl logs -n phishing-detection deployment/phishing-api | grep "connection pool"
   ```

**Resolution**:

1. If connection pool exhausted:
   ```python
   # Increase pool size in config.py
   MONGODB_MAX_POOL_SIZE = 100  # Increase from default
   ```

2. If MongoDB max connections reached:
   ```bash
   # Increase MongoDB max connections
   kubectl exec -n phishing-detection deployment/mongodb -- mongo --eval "db.adminCommand({setParameter: 1, maxConns: 1000})"
   ```

3. If network issue:
   ```bash
   # Check network connectivity
   kubectl exec -n phishing-detection deployment/phishing-api -- ping mongodb
   ```

**Escalation**: If connection errors persist, escalate to database team

## Warning Alerts

### HighAPIResponseTime

**Severity**: Warning

**Description**: 95th percentile response time exceeds 500ms

**Investigation**: Similar to CriticalAPIResponseTime

**Resolution**: 
- Monitor for escalation
- Investigate slow endpoints
- Consider scaling if sustained

---

### LowCacheHitRate

**Severity**: Warning

**Description**: Cache hit rate below 50%

**Symptoms**:
- Increased database load
- Slower response times
- High cache miss rate

**Impact**:
- Degraded performance
- Increased costs
- Higher database load

**Investigation**:

1. Check cache hit rate:
   ```promql
   sum(rate(cache_hits_total[5m])) / sum(rate(cache_requests_total[5m]))
   ```

2. Check cache hit rate by type:
   ```promql
   sum(rate(cache_hits_total[5m])) by (cache_type) / sum(rate(cache_requests_total[5m])) by (cache_type)
   ```

3. Check Redis memory:
   ```bash
   kubectl exec -n phishing-detection deployment/redis -- redis-cli INFO memory
   ```

**Resolution**:

1. If Redis memory full:
   ```bash
   # Increase Redis memory
   kubectl set resources deployment redis -n phishing-detection --limits=memory=4Gi
   ```

2. If TTL too short:
   ```python
   # Increase cache TTL in config
   CACHE_TTL_SECONDS = 3600  # Increase from default
   ```

3. If cache warming needed:
   ```bash
   # Run cache warming script
   python scripts/warm_cache.py
   ```

---

### ExternalAPIFailures

**Severity**: Warning

**Description**: High external API failure rate

**Investigation**:

1. Check API error rate:
   ```promql
   rate(external_api_errors_total[5m])
   ```

2. Identify problematic APIs:
   ```promql
   topk(5, sum(rate(external_api_errors_total[5m])) by (api_name))
   ```

**Resolution**:

1. Check API status pages
2. Implement retry logic
3. Enable circuit breaker
4. Use fallback data sources

---

### HighMemoryUsage

**Severity**: Warning

**Description**: Pod memory usage exceeds 90%

**Investigation**:

1. Check memory usage:
   ```bash
   kubectl top pods -n phishing-detection
   ```

2. Check for memory leaks:
   ```bash
   kubectl logs -n phishing-detection deployment/phishing-api | grep "memory"
   ```

**Resolution**:

1. Increase memory limits:
   ```bash
   kubectl set resources deployment phishing-api -n phishing-detection --limits=memory=4Gi
   ```

2. Restart pod to clear memory:
   ```bash
   kubectl rollout restart deployment/phishing-api -n phishing-detection
   ```

---

### HighCPUUsage

**Severity**: Warning

**Description**: Pod CPU usage exceeds 90%

**Investigation**:

1. Check CPU usage:
   ```bash
   kubectl top pods -n phishing-detection
   ```

2. Check for CPU-intensive operations:
   ```bash
   kubectl logs -n phishing-detection deployment/phishing-api | grep "slow"
   ```

**Resolution**:

1. Scale up replicas:
   ```bash
   kubectl scale deployment phishing-api -n phishing-detection --replicas=5
   ```

2. Increase CPU limits:
   ```bash
   kubectl set resources deployment phishing-api -n phishing-detection --limits=cpu=2000m
   ```

## General Troubleshooting Steps

### 1. Check System Health

```bash
# Check all pods
kubectl get pods -n phishing-detection

# Check services
kubectl get svc -n phishing-detection

# Check recent events
kubectl get events -n phishing-detection --sort-by='.lastTimestamp'
```

### 2. Check Logs

```bash
# Application logs
kubectl logs -n phishing-detection deployment/phishing-api --tail=100

# Follow logs
kubectl logs -n phishing-detection deployment/phishing-api -f

# Previous container logs (if crashed)
kubectl logs -n phishing-detection deployment/phishing-api --previous
```

### 3. Check Metrics

```bash
# Port-forward to Prometheus
kubectl port-forward -n phishing-detection svc/prometheus 9090:9090

# Port-forward to Grafana
kubectl port-forward -n phishing-detection svc/grafana 3000:3000
```

### 4. Check Configuration

```bash
# Check ConfigMaps
kubectl get configmap -n phishing-detection

# Check Secrets
kubectl get secrets -n phishing-detection

# Describe deployment
kubectl describe deployment phishing-api -n phishing-detection
```

## Escalation Procedures

### Level 1: On-Call Engineer
- Initial response
- Basic troubleshooting
- Restart services if needed

### Level 2: Engineering Team
- Complex issues
- Code changes required
- Performance optimization

### Level 3: Platform Team
- Infrastructure issues
- Kubernetes problems
- Network issues

### Level 4: Database Team
- Database corruption
- Complex queries
- Backup/restore

## Post-Incident Procedures

1. **Document the incident**:
   - What happened
   - When it happened
   - How it was resolved
   - Root cause

2. **Create post-mortem**:
   - Timeline of events
   - Impact assessment
   - Action items

3. **Update runbook**:
   - Add new scenarios
   - Update resolution steps
   - Improve monitoring

4. **Implement preventive measures**:
   - Add new alerts
   - Improve error handling
   - Enhance monitoring

## Contact Information

- **On-Call Engineer**: [PagerDuty rotation]
- **Engineering Team**: #phishing-detection-eng
- **Platform Team**: #platform-support
- **Database Team**: #database-support

## References

- [Monitoring and Alerting Guide](MONITORING_AND_ALERTING.md)
- [Metrics Catalog](METRICS_CATALOG.md)
- [Kubernetes Deployment Guide](../KUBERNETES_DEPLOYMENT.md)

# Incident Response Runbook

## Overview

This runbook provides procedures for responding to production incidents in the Phishing Detection System. Follow these procedures to quickly diagnose, mitigate, and resolve incidents while minimizing impact to users.

## Table of Contents

1. [Incident Severity Levels](#incident-severity-levels)
2. [Escalation Procedures](#escalation-procedures)
3. [Common Incident Scenarios](#common-incident-scenarios)
4. [Performance Degradation Response](#performance-degradation-response)
5. [Security Incident Response](#security-incident-response)
6. [Data Loss Recovery](#data-loss-recovery)
7. [Post-Incident Procedures](#post-incident-procedures)

---

## Incident Severity Levels

### SEV-1: Critical

**Definition**: Complete service outage or severe degradation affecting all users

**Examples**:
- API completely down
- Database unavailable
- Data breach or security compromise
- Data loss

**Response Time**: Immediate (< 5 minutes)

**Escalation**: Immediate to on-call engineer and engineering lead

**Communication**: Update status page every 15 minutes

### SEV-2: High

**Definition**: Significant degradation affecting many users

**Examples**:
- High error rate (>5%)
- Severe performance degradation (>2s response time)
- Partial service outage
- External API failures

**Response Time**: < 15 minutes

**Escalation**: On-call engineer, escalate to team lead if not resolved in 30 minutes

**Communication**: Update status page every 30 minutes

### SEV-3: Medium

**Definition**: Minor degradation affecting some users

**Examples**:
- Moderate error rate (1-5%)
- Performance degradation (500ms-2s response time)
- Non-critical feature unavailable
- Cache failures

**Response Time**: < 1 hour

**Escalation**: On-call engineer, escalate if not resolved in 2 hours

**Communication**: Update status page every hour

### SEV-4: Low

**Definition**: Minor issues with minimal user impact

**Examples**:
- Low error rate (<1%)
- Minor performance issues
- Non-critical alerts
- Monitoring issues

**Response Time**: < 4 hours

**Escalation**: On-call engineer, can be handled during business hours

**Communication**: Internal only, no status page update required

---

## Escalation Procedures

### Escalation Chain

```
Level 1: On-Call Engineer
    ↓ (15 min for SEV-1, 30 min for SEV-2)
Level 2: Engineering Team Lead
    ↓ (30 min for SEV-1, 1 hour for SEV-2)
Level 3: Engineering Manager
    ↓ (1 hour for SEV-1)
Level 4: CTO
```

### When to Escalate

**Immediate Escalation (SEV-1)**:
- Service completely down
- Data breach suspected
- Data loss detected
- Unable to diagnose within 15 minutes

**Escalate After 30 Minutes (SEV-2)**:
- Issue not resolved
- Root cause unclear
- Requires code changes
- Requires infrastructure changes

**Escalate After 2 Hours (SEV-3)**:
- Issue persists
- Workaround not effective
- Requires architectural changes

### Escalation Contacts

```bash
# On-Call Engineer
PagerDuty: [rotation schedule]
Slack: #phishing-detection-oncall

# Engineering Team Lead
Email: team-lead@company.com
Phone: +1-XXX-XXX-XXXX
Slack: @team-lead

# Engineering Manager
Email: eng-manager@company.com
Phone: +1-XXX-XXX-XXXX
Slack: @eng-manager

# Platform Team
Slack: #platform-support
PagerDuty: platform-oncall

# Database Team
Slack: #database-support
PagerDuty: database-oncall

# Security Team
Slack: #security-incidents
PagerDuty: security-oncall
```

---

## Common Incident Scenarios

### Scenario 1: Complete API Outage

**Symptoms**:
- All API requests failing
- Health checks failing
- No pods running or all pods in CrashLoopBackOff

**Immediate Actions**:

1. **Declare SEV-1 Incident**
   ```bash
   # Post in Slack
   /incident declare sev-1 "API Complete Outage"
   ```

2. **Check Pod Status**
   ```bash
   kubectl get pods -n phishing-detection
   kubectl describe pod <failing-pod> -n phishing-detection
   kubectl logs <failing-pod> -n phishing-detection --previous
   ```

3. **Check Recent Changes**
   ```bash
   # Check recent deployments
   kubectl rollout history deployment/phishing-api -n phishing-detection
   
   # Check recent events
   kubectl get events -n phishing-detection --sort-by='.lastTimestamp' | head -20
   ```

4. **Quick Mitigation**
   ```bash
   # Option A: Rollback to previous version
   kubectl rollout undo deployment/phishing-api -n phishing-detection
   
   # Option B: Restart pods
   kubectl rollout restart deployment/phishing-api -n phishing-detection
   
   # Option C: Scale down and up
   kubectl scale deployment phishing-api --replicas=0 -n phishing-detection
   kubectl scale deployment phishing-api --replicas=3 -n phishing-detection
   ```

5. **Verify Recovery**
   ```bash
   # Check pods are running
   kubectl get pods -l app=phishing-api -n phishing-detection
   
   # Test health endpoint
   kubectl exec -it deployment/phishing-api -n phishing-detection -- \
     curl http://localhost:8000/api/v1/health
   ```

**Root Cause Investigation**:
- Review deployment logs
- Check configuration changes
- Review database connectivity
- Check resource constraints
- Review external dependencies

**Communication Template**:
```
[INCIDENT] SEV-1: API Complete Outage

Status: Investigating / Mitigated / Resolved
Start Time: YYYY-MM-DD HH:MM UTC
Impact: All API requests failing, 100% of users affected

Current Actions:
- Rolled back to previous version
- Investigating root cause

Next Update: 15 minutes
```

---

### Scenario 2: Database Connection Failures

**Symptoms**:
- API returning 500 errors
- Database connection errors in logs
- Intermittent failures

**Immediate Actions**:

1. **Declare Incident** (SEV-1 or SEV-2 depending on impact)

2. **Check Database Status**
   ```bash
   # Check MongoDB pod
   kubectl get pods -l app=mongodb -n phishing-detection
   
   # Check MongoDB logs
   kubectl logs deployment/mongodb -n phishing-detection --tail=100
   
   # Test MongoDB connection
   kubectl exec -it deployment/mongodb -n phishing-detection -- \
     mongosh -u admin -p "$MONGODB_PASSWORD" --authenticationDatabase admin \
     --eval "db.adminCommand('ping')"
   ```

3. **Check Connection Pool**
   ```bash
   # Check API logs for connection pool errors
   kubectl logs deployment/phishing-api -n phishing-detection | grep "connection pool"
   
   # Check MongoDB connections
   kubectl exec -it deployment/mongodb -n phishing-detection -- \
     mongosh -u admin -p "$MONGODB_PASSWORD" --authenticationDatabase admin \
     --eval "db.serverStatus().connections"
   ```

4. **Quick Mitigation**
   ```bash
   # Option A: Restart MongoDB
   kubectl rollout restart deployment/mongodb -n phishing-detection
   
   # Option B: Restart API (to reset connection pool)
   kubectl rollout restart deployment/phishing-api -n phishing-detection
   
   # Option C: Scale down API temporarily
   kubectl scale deployment phishing-api --replicas=1 -n phishing-detection
   ```

5. **Verify Recovery**
   ```bash
   # Test database connection
   kubectl exec -it deployment/phishing-api -n phishing-detection -- \
     python -c "from app.database import get_database; db = get_database(); print(db.command('ping'))"
   ```

**Root Cause Investigation**:
- Check MongoDB resource usage
- Review connection pool configuration
- Check network policies
- Review recent database changes
- Check for slow queries

---

### Scenario 3: High Error Rate

**Symptoms**:
- Error rate >1%
- Increased 5xx responses
- User complaints

**Immediate Actions**:

1. **Declare Incident** (SEV-2 or SEV-3 depending on error rate)

2. **Identify Error Types**
   ```bash
   # Check error logs
   kubectl logs deployment/phishing-api -n phishing-detection | grep ERROR | tail -50
   
   # Check error metrics in Prometheus
   # Query: rate(http_requests_total{status=~"5.."}[5m])
   ```

3. **Identify Affected Endpoints**
   ```bash
   # Check which endpoints are failing
   kubectl logs deployment/phishing-api -n phishing-detection | \
     grep ERROR | awk '{print $5}' | sort | uniq -c | sort -rn
   ```

4. **Quick Mitigation**
   ```bash
   # If specific endpoint is failing, disable it temporarily
   # Update ConfigMap to disable feature
   kubectl patch configmap phishing-api-config -n phishing-detection \
     --type merge -p '{"data":{"FEATURE_VISUAL_ANALYSIS":"false"}}'
   
   # Restart API
   kubectl rollout restart deployment/phishing-api -n phishing-detection
   ```

5. **Verify Mitigation**
   ```bash
   # Check error rate decreased
   # Monitor Grafana dashboard
   kubectl port-forward -n monitoring svc/prometheus-grafana 3000:80
   ```

**Root Cause Investigation**:
- Review recent code changes
- Check external API status
- Review database performance
- Check resource constraints
- Review error patterns

---

### Scenario 4: External API Failures

**Symptoms**:
- Gemini API errors
- MISP/OTX API errors
- Timeout errors

**Immediate Actions**:

1. **Declare Incident** (SEV-2 or SEV-3)

2. **Identify Failing API**
   ```bash
   # Check external API errors
   kubectl logs deployment/phishing-api -n phishing-detection | \
     grep "external_api_error"
   ```

3. **Check API Status**
   ```bash
   # Check Gemini API status
   curl https://status.cloud.google.com/
   
   # Check MISP status
   curl -I "$MISP_URL/servers/getVersion"
   
   # Check OTX status
   curl -I https://otx.alienvault.com/api/v1/pulses/subscribed
   ```

4. **Enable Fallback**
   ```bash
   # Enable circuit breaker
   kubectl patch configmap phishing-api-config -n phishing-detection \
     --type merge -p '{"data":{"CIRCUIT_BREAKER_ENABLED":"true"}}'
   
   # Restart API
   kubectl rollout restart deployment/phishing-api -n phishing-detection
   ```

5. **Monitor Recovery**
   ```bash
   # Check external API success rate
   # Query: rate(external_api_requests_total{status="success"}[5m])
   ```

**Root Cause Investigation**:
- Check API provider status pages
- Review API rate limits
- Check network connectivity
- Review API credentials
- Check timeout configuration

---

## Performance Degradation Response

### High Response Time (>500ms)

**Investigation Steps**:

1. **Check Current Response Times**
   ```bash
   # Port-forward to Prometheus
   kubectl port-forward -n monitoring svc/prometheus-operated 9090:9090
   
   # Query: histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))
   ```

2. **Identify Slow Endpoints**
   ```bash
   # Check slow requests in logs
   kubectl logs deployment/phishing-api -n phishing-detection | \
     grep "slow_request" | tail -20
   ```

3. **Check Resource Usage**
   ```bash
   # Check CPU and memory
   kubectl top pods -n phishing-detection
   
   # Check database performance
   kubectl exec -it deployment/mongodb -n phishing-detection -- \
     mongosh -u admin -p "$MONGODB_PASSWORD" --authenticationDatabase admin \
     --eval "db.currentOp()"
   ```

4. **Check Cache Performance**
   ```bash
   # Check cache hit rate
   kubectl exec -it deployment/redis -n phishing-detection -- \
     redis-cli -a "$REDIS_PASSWORD" INFO stats
   ```

**Mitigation Actions**:

```bash
# Scale horizontally
kubectl scale deployment phishing-api --replicas=5 -n phishing-detection

# Increase resources
kubectl set resources deployment phishing-api -n phishing-detection \
  --limits=cpu=4,memory=8Gi

# Warm cache
kubectl exec -it deployment/phishing-api -n phishing-detection -- \
  python scripts/warm_cache.py

# Optimize database queries
kubectl exec -it deployment/mongodb -n phishing-detection -- \
  mongosh -u admin -p "$MONGODB_PASSWORD" --authenticationDatabase admin \
  --eval "db.getSiblingDB('phishing_detection').url_analyses.getIndexes()"
```

---

## Security Incident Response

### Suspected Data Breach

**⚠️ CRITICAL: Follow security incident procedures**

**Immediate Actions**:

1. **Declare SEV-1 Security Incident**
   ```bash
   # Alert security team immediately
   /incident declare sev-1-security "Suspected Data Breach"
   ```

2. **Isolate Affected Systems**
   ```bash
   # Block external access
   kubectl delete ingress phishing-api-ingress -n phishing-detection
   
   # Scale down API
   kubectl scale deployment phishing-api --replicas=0 -n phishing-detection
   ```

3. **Preserve Evidence**
   ```bash
   # Export all logs
   kubectl logs deployment/phishing-api -n phishing-detection --all-containers=true > incident-logs.txt
   
   # Export database
   kubectl exec -it deployment/mongodb -n phishing-detection -- \
     mongodump --out=/backup/incident-$(date +%Y%m%d-%H%M%S)
   
   # Export metrics
   # Save Prometheus data
   ```

4. **Notify Stakeholders**
   - Security team
   - Legal team
   - Management
   - Affected users (if confirmed)

5. **Begin Investigation**
   - Review access logs
   - Check for unauthorized access
   - Review recent changes
   - Check for malicious activity
   - Preserve all evidence

**Do NOT**:
- Delete any logs or data
- Restart systems without security team approval
- Communicate publicly without legal approval

---

### Unauthorized Access Detected

**Immediate Actions**:

1. **Declare Security Incident**

2. **Revoke Access**
   ```bash
   # Rotate all secrets
   kubectl delete secret phishing-api-secrets -n phishing-detection
   ./k8s/update-secrets.sh
   
   # Rotate API keys
   # Update Gemini API key
   # Update MISP API key
   # Update OTX API key
   ```

3. **Review Access Logs**
   ```bash
   # Check API access logs
   kubectl logs deployment/phishing-api -n phishing-detection | \
     grep "authentication"
   
   # Check database access
   kubectl exec -it deployment/mongodb -n phishing-detection -- \
     mongosh -u admin -p "$MONGODB_PASSWORD" --authenticationDatabase admin \
     --eval "db.system.profile.find().sort({ts:-1}).limit(100)"
   ```

4. **Block Suspicious IPs**
   ```bash
   # Update network policy
   kubectl apply -f - <<EOF
   apiVersion: networking.k8s.io/v1
   kind: NetworkPolicy
   metadata:
     name: block-suspicious-ips
     namespace: phishing-detection
   spec:
     podSelector:
       matchLabels:
         app: phishing-api
     policyTypes:
     - Ingress
     ingress:
     - from:
       - ipBlock:
           cidr: 0.0.0.0/0
           except:
           - <suspicious-ip>/32
   EOF
   ```

---

## Data Loss Recovery

### Database Data Loss

**Immediate Actions**:

1. **Declare SEV-1 Incident**

2. **Assess Data Loss**
   ```bash
   # Check database status
   kubectl exec -it deployment/mongodb -n phishing-detection -- \
     mongosh -u admin -p "$MONGODB_PASSWORD" --authenticationDatabase admin \
     --eval "db.getSiblingDB('phishing_detection').stats()"
   
   # Check collections
   kubectl exec -it deployment/mongodb -n phishing-detection -- \
     mongosh -u admin -p "$MONGODB_PASSWORD" --authenticationDatabase admin \
     --eval "db.getSiblingDB('phishing_detection').getCollectionNames()"
   ```

3. **Stop All Writes**
   ```bash
   # Scale down API
   kubectl scale deployment phishing-api --replicas=0 -n phishing-detection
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
   # Check data integrity
   kubectl exec -it deployment/mongodb -n phishing-detection -- \
     mongosh -u admin -p "$MONGODB_PASSWORD" --authenticationDatabase admin \
     --eval "db.getSiblingDB('phishing_detection').url_analyses.count()"
   ```

6. **Resume Operations**
   ```bash
   # Scale up API
   kubectl scale deployment phishing-api --replicas=3 -n phishing-detection
   
   # Verify API is working
   kubectl exec -it deployment/phishing-api -n phishing-detection -- \
     curl http://localhost:8000/api/v1/health
   ```

---

## Post-Incident Procedures

### Immediate Post-Incident (Within 1 Hour)

1. **Verify Resolution**
   - Confirm issue is fully resolved
   - Verify all systems are healthy
   - Check metrics are normal

2. **Update Status Page**
   ```
   [RESOLVED] Incident Title
   
   The incident has been resolved. All systems are operating normally.
   
   Timeline:
   - HH:MM UTC: Incident detected
   - HH:MM UTC: Mitigation applied
   - HH:MM UTC: Incident resolved
   
   Root Cause: [Brief description]
   
   We apologize for any inconvenience.
   ```

3. **Internal Communication**
   - Notify all stakeholders
   - Thank responders
   - Schedule post-mortem

### Post-Mortem (Within 48 Hours)

**Post-Mortem Template**:

```markdown
# Post-Mortem: [Incident Title]

## Incident Summary
- **Date**: YYYY-MM-DD
- **Duration**: X hours Y minutes
- **Severity**: SEV-X
- **Impact**: [Description of user impact]

## Timeline
- HH:MM UTC: [Event]
- HH:MM UTC: [Event]
- HH:MM UTC: [Event]

## Root Cause
[Detailed explanation of what caused the incident]

## Resolution
[How the incident was resolved]

## What Went Well
- [Item 1]
- [Item 2]

## What Went Wrong
- [Item 1]
- [Item 2]

## Action Items
- [ ] [Action 1] - Owner: [Name] - Due: [Date]
- [ ] [Action 2] - Owner: [Name] - Due: [Date]

## Lessons Learned
[Key takeaways]
```

### Follow-Up Actions

1. **Update Runbooks**
   - Add new scenarios
   - Update procedures
   - Improve documentation

2. **Implement Preventive Measures**
   - Add new alerts
   - Improve monitoring
   - Enhance error handling
   - Add automated recovery

3. **Training**
   - Share learnings with team
   - Update incident response training
   - Practice incident scenarios

---

## Incident Response Checklist

### During Incident

- [ ] Declare incident with severity level
- [ ] Notify on-call engineer
- [ ] Update status page
- [ ] Start incident timeline
- [ ] Diagnose issue
- [ ] Apply mitigation
- [ ] Verify mitigation
- [ ] Escalate if needed
- [ ] Update stakeholders regularly
- [ ] Document all actions

### After Incident

- [ ] Verify full resolution
- [ ] Update status page (resolved)
- [ ] Notify stakeholders
- [ ] Schedule post-mortem
- [ ] Write post-mortem document
- [ ] Create action items
- [ ] Update runbooks
- [ ] Implement preventive measures
- [ ] Share learnings

---

## Support Contacts

- **Security Team**: #security-incidents, security-oncall@pagerduty
- **On-Call Engineer**: #phishing-detection-oncall
- **Engineering Team**: #phishing-detection-eng
- **Platform Team**: #platform-support
- **Database Team**: #database-support
- **Management**: [escalation list]

## References

- [Deployment Runbook](DEPLOYMENT_RUNBOOK.md)
- [Operations Runbook](OPERATIONS_RUNBOOK.md)
- [Alert Runbook](../ALERT_RUNBOOK.md)
- [Security Incident Response Policy](https://company.com/security-policy)

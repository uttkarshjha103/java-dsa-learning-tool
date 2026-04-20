# Monitoring Stack Troubleshooting Guide

## Common Issues and Solutions

### Issue 1: Prometheus Not Scraping Metrics

**Symptoms**:
- No data in Grafana dashboards
- Prometheus targets showing as "DOWN"
- Empty metrics in Prometheus UI

**Diagnosis**:

1. Check Prometheus targets:
   ```bash
   kubectl port-forward -n phishing-detection svc/prometheus 9090:9090
   # Visit: http://localhost:9090/targets
   ```

2. Check if API is exposing metrics:
   ```bash
   kubectl port-forward -n phishing-detection svc/phishing-api 8000:8000
   curl http://localhost:8000/metrics
   ```

3. Check Prometheus logs:
   ```bash
   kubectl logs -n phishing-detection deployment/prometheus | grep -i error
   ```

**Solutions**:

1. If API metrics endpoint is not responding:
   ```bash
   # Check API pod status
   kubectl get pods -n phishing-detection | grep phishing-api
   
   # Check API logs
   kubectl logs -n phishing-detection deployment/phishing-api
   
   # Restart API if needed
   kubectl rollout restart deployment/phishing-api -n phishing-detection
   ```

2. If Prometheus can't reach API:
   ```bash
   # Check service
   kubectl get svc -n phishing-detection | grep phishing-api
   
   # Test connectivity from Prometheus pod
   kubectl exec -n phishing-detection deployment/prometheus -- wget -O- http://phishing-api:8000/metrics
   ```

3. If scrape configuration is wrong:
   ```bash
   # Edit prometheus-deployment.yaml
   # Verify scrape_configs section
   # Apply changes
   kubectl apply -f k8s/monitoring/prometheus-deployment.yaml
   kubectl rollout restart deployment/prometheus -n phishing-detection
   ```

---

### Issue 2: Grafana Dashboards Show "No Data"

**Symptoms**:
- Dashboards load but show "No data"
- Panels are empty
- Time series queries return no results

**Diagnosis**:

1. Check Prometheus data source:
   - Login to Grafana
   - Go to Configuration → Data Sources
   - Click on Prometheus
   - Click "Test" button

2. Check if Prometheus has data:
   ```bash
   kubectl port-forward -n phishing-detection svc/prometheus 9090:9090
   # Visit: http://localhost:9090
   # Run query: up
   ```

3. Check time range in Grafana:
   - Ensure time range includes period with data
   - Try "Last 5 minutes" or "Last 1 hour"

**Solutions**:

1. If data source test fails:
   ```bash
   # Check Prometheus service
   kubectl get svc -n phishing-detection | grep prometheus
   
   # Update data source URL in Grafana
   # Should be: http://prometheus:9090
   ```

2. If Prometheus has no data:
   - Wait for scrape interval (10-15 seconds)
   - Generate some traffic to API
   - Check Prometheus targets are UP

3. If queries are wrong:
   - Edit dashboard panel
   - Verify PromQL query syntax
   - Test query in Prometheus UI first

---

### Issue 3: Alerts Not Firing

**Symptoms**:
- No alerts in AlertManager
- No notifications received
- Alert rules not evaluating

**Diagnosis**:

1. Check alert rules in Prometheus:
   ```bash
   kubectl port-forward -n phishing-detection svc/prometheus 9090:9090
   # Visit: http://localhost:9090/alerts
   ```

2. Check AlertManager status:
   ```bash
   kubectl port-forward -n phishing-detection svc/alertmanager 9093:9093
   # Visit: http://localhost:9093
   ```

3. Check AlertManager logs:
   ```bash
   kubectl logs -n phishing-detection deployment/alertmanager
   ```

**Solutions**:

1. If alert rules not loaded:
   ```bash
   # Check Prometheus configuration
   kubectl exec -n phishing-detection deployment/prometheus -- cat /etc/prometheus/rules/alert_rules.yml
   
   # Reload Prometheus
   kubectl exec -n phishing-detection deployment/prometheus -- kill -HUP 1
   ```

2. If alerts firing but not in AlertManager:
   ```bash
   # Check Prometheus AlertManager configuration
   kubectl exec -n phishing-detection deployment/prometheus -- cat /etc/prometheus/prometheus.yml | grep alertmanager
   
   # Should show: alertmanager:9093
   ```

3. If notifications not sent:
   ```bash
   # Check AlertManager configuration
   kubectl get configmap alertmanager-config -n phishing-detection -o yaml
   
   # Verify webhook URLs and API keys
   # Test webhook manually:
   curl -X POST -H 'Content-type: application/json' \
     --data '{"text":"Test alert"}' \
     YOUR_SLACK_WEBHOOK_URL
   ```

---

### Issue 4: High Prometheus Memory Usage

**Symptoms**:
- Prometheus pod OOMKilled
- Slow query performance
- High memory usage in metrics

**Diagnosis**:

1. Check memory usage:
   ```bash
   kubectl top pod -n phishing-detection | grep prometheus
   ```

2. Check TSDB stats:
   ```bash
   kubectl port-forward -n phishing-detection svc/prometheus 9090:9090
   # Visit: http://localhost:9090/tsdb-status
   ```

3. Check metric cardinality:
   ```promql
   # In Prometheus UI
   count({__name__=~".+"}) by (__name__)
   ```

**Solutions**:

1. Reduce retention time:
   ```yaml
   # Edit prometheus-deployment.yaml
   args:
     - '--storage.tsdb.retention.time=15d'  # Reduce from 30d
   ```

2. Increase memory limits:
   ```yaml
   # Edit prometheus-deployment.yaml
   resources:
     limits:
       memory: 8Gi  # Increase from 4Gi
   ```

3. Reduce scrape frequency:
   ```yaml
   # Edit prometheus-deployment.yaml
   scrape_interval: 30s  # Increase from 15s
   ```

4. Reduce metric cardinality:
   - Review labels on metrics
   - Remove high-cardinality labels
   - Use recording rules for expensive queries

---

### Issue 5: Grafana Login Issues

**Symptoms**:
- Cannot login to Grafana
- "Invalid username or password"
- Locked out of admin account

**Diagnosis**:

1. Check Grafana logs:
   ```bash
   kubectl logs -n phishing-detection deployment/grafana | grep -i auth
   ```

2. Check credentials secret:
   ```bash
   kubectl get secret grafana-credentials -n phishing-detection -o yaml
   ```

**Solutions**:

1. Reset admin password:
   ```bash
   # Get Grafana pod name
   POD=$(kubectl get pod -n phishing-detection -l app=grafana -o jsonpath='{.items[0].metadata.name}')
   
   # Reset password
   kubectl exec -n phishing-detection $POD -- grafana-cli admin reset-admin-password newpassword
   ```

2. Update credentials secret:
   ```bash
   # Edit grafana-deployment.yaml
   # Update admin-password
   kubectl apply -f k8s/monitoring/grafana-deployment.yaml
   kubectl rollout restart deployment/grafana -n phishing-detection
   ```

---

### Issue 6: Missing Metrics

**Symptoms**:
- Specific metrics not appearing
- Metrics were working before
- Some endpoints not tracked

**Diagnosis**:

1. Check if metric is being generated:
   ```bash
   kubectl port-forward -n phishing-detection svc/phishing-api 8000:8000
   curl http://localhost:8000/metrics | grep metric_name
   ```

2. Check Prometheus scrape:
   ```bash
   kubectl port-forward -n phishing-detection svc/prometheus 9090:9090
   # Query: metric_name
   ```

3. Check application logs:
   ```bash
   kubectl logs -n phishing-detection deployment/phishing-api | grep metric
   ```

**Solutions**:

1. If metric not in /metrics endpoint:
   - Check if tracking function is called
   - Verify metric is registered
   - Check for errors in application logs

2. If metric in /metrics but not in Prometheus:
   - Check scrape interval
   - Verify metric name matches query
   - Check for label mismatches

3. If metric disappeared:
   - Check if application restarted
   - Verify metric type (Counter vs Gauge)
   - Check retention period

---

### Issue 7: Slow Dashboard Loading

**Symptoms**:
- Grafana dashboards take long to load
- Queries timeout
- Browser becomes unresponsive

**Diagnosis**:

1. Check query performance in Prometheus:
   ```bash
   kubectl port-forward -n phishing-detection svc/prometheus 9090:9090
   # Run dashboard queries manually
   # Check execution time
   ```

2. Check Grafana logs:
   ```bash
   kubectl logs -n phishing-detection deployment/grafana | grep -i timeout
   ```

**Solutions**:

1. Optimize queries:
   - Use recording rules for expensive queries
   - Reduce time range
   - Use appropriate aggregation functions

2. Increase query timeout:
   ```yaml
   # Edit grafana-deployment.yaml
   env:
     - name: GF_DATAPROXY_TIMEOUT
       value: "300"  # Increase timeout
   ```

3. Use recording rules:
   ```yaml
   # Add to prometheus-deployment.yaml
   groups:
     - name: recording_rules
       interval: 30s
       rules:
         - record: job:http_error_rate:rate5m
           expr: sum(rate(http_requests_total{status=~"5.."}[5m])) / sum(rate(http_requests_total[5m]))
   ```

---

### Issue 8: AlertManager Not Sending Notifications

**Symptoms**:
- Alerts visible in AlertManager
- No Slack/PagerDuty notifications
- Webhook errors in logs

**Diagnosis**:

1. Check AlertManager logs:
   ```bash
   kubectl logs -n phishing-detection deployment/alertmanager | grep -i error
   ```

2. Check alert status:
   ```bash
   kubectl port-forward -n phishing-detection svc/alertmanager 9093:9093
   # Visit: http://localhost:9093/#/alerts
   ```

3. Test webhook manually:
   ```bash
   curl -X POST -H 'Content-type: application/json' \
     --data '{"text":"Test"}' \
     YOUR_WEBHOOK_URL
   ```

**Solutions**:

1. If webhook URL is wrong:
   ```bash
   # Edit alertmanager-deployment.yaml
   # Update slack_api_url or service_key
   kubectl apply -f k8s/monitoring/alertmanager-deployment.yaml
   kubectl rollout restart deployment/alertmanager -n phishing-detection
   ```

2. If network connectivity issue:
   ```bash
   # Test from AlertManager pod
   kubectl exec -n phishing-detection deployment/alertmanager -- wget -O- YOUR_WEBHOOK_URL
   ```

3. If alert routing is wrong:
   ```bash
   # Check routing configuration
   kubectl get configmap alertmanager-config -n phishing-detection -o yaml
   
   # Verify route matches alert labels
   ```

---

### Issue 9: Exporter Pods Not Running

**Symptoms**:
- MongoDB or Redis exporter pods failing
- No database/cache metrics
- Exporter in CrashLoopBackOff

**Diagnosis**:

1. Check exporter pod status:
   ```bash
   kubectl get pods -n phishing-detection | grep exporter
   ```

2. Check exporter logs:
   ```bash
   kubectl logs -n phishing-detection deployment/mongodb-exporter
   kubectl logs -n phishing-detection deployment/redis-exporter
   ```

**Solutions**:

1. If connection refused:
   ```bash
   # Check MongoDB/Redis service
   kubectl get svc -n phishing-detection | grep -E "mongodb|redis"
   
   # Test connectivity
   kubectl exec -n phishing-detection deployment/mongodb-exporter -- ping mongodb
   ```

2. If authentication failed:
   ```bash
   # Update exporter configuration with credentials
   # Edit exporters.yaml
   kubectl apply -f k8s/monitoring/exporters.yaml
   ```

3. If image pull error:
   ```bash
   # Check image name and tag
   # Verify image exists
   docker pull percona/mongodb_exporter:0.40
   docker pull oliver006/redis_exporter:v1.55.0
   ```

---

### Issue 10: Persistent Volume Issues

**Symptoms**:
- Prometheus/Grafana pod pending
- PVC not bound
- Data loss after restart

**Diagnosis**:

1. Check PVC status:
   ```bash
   kubectl get pvc -n phishing-detection
   ```

2. Check PV status:
   ```bash
   kubectl get pv | grep phishing-detection
   ```

3. Check events:
   ```bash
   kubectl get events -n phishing-detection | grep -i volume
   ```

**Solutions**:

1. If PVC pending:
   ```bash
   # Check storage class
   kubectl get storageclass
   
   # Create storage class if needed
   # Or update PVC to use existing storage class
   ```

2. If no space available:
   ```bash
   # Check node disk space
   kubectl get nodes
   kubectl describe node <node-name> | grep -i disk
   
   # Increase PVC size or clean up old data
   ```

3. If PV not released:
   ```bash
   # Delete PVC
   kubectl delete pvc <pvc-name> -n phishing-detection
   
   # Delete PV
   kubectl delete pv <pv-name>
   
   # Recreate
   kubectl apply -f k8s/monitoring/prometheus-deployment.yaml
   ```

---

## General Troubleshooting Commands

```bash
# Check all monitoring components
kubectl get all -n phishing-detection | grep -E "prometheus|grafana|alertmanager|exporter"

# Check pod status
kubectl get pods -n phishing-detection -o wide

# Check pod logs
kubectl logs -n phishing-detection <pod-name> --tail=100

# Check pod events
kubectl describe pod -n phishing-detection <pod-name>

# Check services
kubectl get svc -n phishing-detection

# Check configmaps
kubectl get configmap -n phishing-detection

# Check secrets
kubectl get secrets -n phishing-detection

# Check resource usage
kubectl top pods -n phishing-detection

# Restart deployment
kubectl rollout restart deployment/<deployment-name> -n phishing-detection

# Check deployment status
kubectl rollout status deployment/<deployment-name> -n phishing-detection
```

## Getting Help

1. Check documentation:
   - [Monitoring and Alerting Guide](MONITORING_AND_ALERTING.md)
   - [Metrics Catalog](METRICS_CATALOG.md)
   - [Alert Runbook](ALERT_RUNBOOK.md)

2. Check logs for errors

3. Verify configuration files

4. Test components individually

5. Contact platform team if issue persists

## Useful Links

- [Prometheus Documentation](https://prometheus.io/docs/)
- [Grafana Documentation](https://grafana.com/docs/)
- [AlertManager Documentation](https://prometheus.io/docs/alerting/latest/alertmanager/)
- [PromQL Cheat Sheet](https://promlabs.com/promql-cheat-sheet/)

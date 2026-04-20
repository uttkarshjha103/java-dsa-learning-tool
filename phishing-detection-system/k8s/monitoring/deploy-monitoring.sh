#!/bin/bash

# Deploy Monitoring Stack (Prometheus, Grafana, AlertManager)
# This script deploys the complete monitoring and alerting infrastructure

set -e

NAMESPACE="phishing-detection"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "========================================="
echo "Deploying Monitoring Stack"
echo "========================================="

# Check if namespace exists
if ! kubectl get namespace "$NAMESPACE" &> /dev/null; then
    echo "Creating namespace: $NAMESPACE"
    kubectl create namespace "$NAMESPACE"
fi

# Deploy Prometheus
echo ""
echo "Deploying Prometheus..."
kubectl apply -f "$SCRIPT_DIR/prometheus-deployment.yaml"

# Deploy AlertManager
echo ""
echo "Deploying AlertManager..."
kubectl apply -f "$SCRIPT_DIR/alertmanager-deployment.yaml"

# Deploy Grafana
echo ""
echo "Deploying Grafana..."
kubectl apply -f "$SCRIPT_DIR/grafana-dashboards.yaml"
kubectl apply -f "$SCRIPT_DIR/grafana-deployment.yaml"

# Deploy Exporters
echo ""
echo "Deploying MongoDB and Redis Exporters..."
kubectl apply -f "$SCRIPT_DIR/exporters.yaml"

# Wait for deployments to be ready
echo ""
echo "Waiting for deployments to be ready..."
kubectl wait --for=condition=available --timeout=300s \
    deployment/prometheus \
    deployment/alertmanager \
    deployment/grafana \
    deployment/mongodb-exporter \
    deployment/redis-exporter \
    -n "$NAMESPACE"

echo ""
echo "========================================="
echo "Monitoring Stack Deployed Successfully!"
echo "========================================="
echo ""
echo "Access URLs (using port-forward):"
echo ""
echo "Prometheus:"
echo "  kubectl port-forward -n $NAMESPACE svc/prometheus 9090:9090"
echo "  Then visit: http://localhost:9090"
echo ""
echo "Grafana:"
echo "  kubectl port-forward -n $NAMESPACE svc/grafana 3000:3000"
echo "  Then visit: http://localhost:3000"
echo "  Default credentials: admin / phishing-detection-grafana-2024"
echo ""
echo "AlertManager:"
echo "  kubectl port-forward -n $NAMESPACE svc/alertmanager 9093:9093"
echo "  Then visit: http://localhost:9093"
echo ""
echo "========================================="
echo "Next Steps:"
echo "========================================="
echo "1. Configure AlertManager with your Slack webhook and PagerDuty key"
echo "   Edit: k8s/monitoring/alertmanager-deployment.yaml"
echo ""
echo "2. Update Prometheus scrape targets if needed"
echo "   Edit: k8s/monitoring/prometheus-deployment.yaml"
echo ""
echo "3. Import Grafana dashboards (already provisioned)"
echo ""
echo "4. Set up Ingress for external access (optional)"
echo ""
echo "========================================="

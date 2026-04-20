#!/bin/bash

# Kubernetes Deployment Script for Phishing Detection System
# This script automates the deployment process

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
NAMESPACE="phishing-detection"
TIMEOUT="300s"

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Phishing Detection System - K8s Deploy${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""

# Function to print colored messages
print_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if kubectl is installed
if ! command -v kubectl &> /dev/null; then
    print_error "kubectl is not installed. Please install kubectl first."
    exit 1
fi

# Check if cluster is accessible
if ! kubectl cluster-info &> /dev/null; then
    print_error "Cannot connect to Kubernetes cluster. Please check your kubeconfig."
    exit 1
fi

print_info "Connected to Kubernetes cluster"
kubectl cluster-info | head -n 1

# Check if secrets are configured
print_warning "Checking secrets configuration..."
if grep -q "CHANGE_ME" secrets.yaml; then
    print_error "Secrets are not configured! Please update secrets.yaml before deployment."
    print_error "Replace all 'CHANGE_ME' values with actual credentials."
    exit 1
fi

print_info "Secrets configuration looks good"

# Step 1: Create namespace
print_info "Creating namespace: $NAMESPACE"
kubectl apply -f namespace.yaml

# Step 2: Apply ConfigMaps
print_info "Applying ConfigMaps..."
kubectl apply -f configmap.yaml

# Step 3: Apply Secrets
print_info "Applying Secrets..."
kubectl apply -f secrets.yaml

# Step 4: Create Persistent Volumes
print_info "Creating Persistent Volume Claims..."
kubectl apply -f persistent-volumes.yaml

# Wait for PVCs to be bound
print_info "Waiting for PVCs to be bound..."
kubectl wait --for=jsonpath='{.status.phase}'=Bound pvc/mongodb-data-pvc -n $NAMESPACE --timeout=$TIMEOUT || true
kubectl wait --for=jsonpath='{.status.phase}'=Bound pvc/redis-data-pvc -n $NAMESPACE --timeout=$TIMEOUT || true

# Step 5: Deploy MongoDB
print_info "Deploying MongoDB..."
kubectl apply -f mongodb-deployment.yaml

print_info "Waiting for MongoDB to be ready..."
kubectl wait --for=condition=ready pod -l app=mongodb -n $NAMESPACE --timeout=$TIMEOUT

# Step 6: Deploy Redis
print_info "Deploying Redis..."
kubectl apply -f redis-deployment.yaml

print_info "Waiting for Redis to be ready..."
kubectl wait --for=condition=ready pod -l app=redis -n $NAMESPACE --timeout=$TIMEOUT

# Step 7: Deploy API
print_info "Deploying Phishing Detection API..."
kubectl apply -f rbac.yaml
kubectl apply -f api-deployment.yaml

print_info "Waiting for API to be ready..."
kubectl wait --for=condition=ready pod -l app=phishing-api -n $NAMESPACE --timeout=$TIMEOUT

# Step 8: Apply HPA
print_info "Configuring Horizontal Pod Autoscaler..."
kubectl apply -f hpa.yaml

# Step 9: Apply Network Policies
print_info "Applying Network Policies..."
kubectl apply -f network-policy.yaml

# Step 10: Apply Pod Disruption Budgets
print_info "Applying Pod Disruption Budgets..."
kubectl apply -f pod-disruption-budget.yaml

# Step 11: Deploy Ingress
print_info "Deploying Ingress..."
kubectl apply -f ingress.yaml

# Step 12: Deploy CronJobs
print_info "Deploying CronJobs for backups and sync..."
kubectl apply -f cronjob-backup.yaml

# Step 13: Optional - Deploy Monitoring
if kubectl get crd servicemonitors.monitoring.coreos.com &> /dev/null; then
    print_info "Prometheus Operator detected. Deploying ServiceMonitor..."
    kubectl apply -f service-monitor.yaml
else
    print_warning "Prometheus Operator not found. Skipping ServiceMonitor deployment."
fi

# Display deployment status
echo ""
print_info "Deployment completed! Checking status..."
echo ""

echo -e "${GREEN}Pods:${NC}"
kubectl get pods -n $NAMESPACE

echo ""
echo -e "${GREEN}Services:${NC}"
kubectl get svc -n $NAMESPACE

echo ""
echo -e "${GREEN}Ingress:${NC}"
kubectl get ingress -n $NAMESPACE

echo ""
echo -e "${GREEN}PVCs:${NC}"
kubectl get pvc -n $NAMESPACE

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Deployment Summary${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""

# Get API service endpoint
API_SERVICE=$(kubectl get svc phishing-api-service -n $NAMESPACE -o jsonpath='{.spec.clusterIP}')
echo -e "API Service IP: ${GREEN}$API_SERVICE${NC}"

# Get Ingress info
INGRESS_HOST=$(kubectl get ingress phishing-api-ingress -n $NAMESPACE -o jsonpath='{.spec.rules[0].host}' 2>/dev/null || echo "Not configured")
echo -e "Ingress Host: ${GREEN}$INGRESS_HOST${NC}"

echo ""
echo -e "${YELLOW}Next Steps:${NC}"
echo "1. Test the API health endpoint:"
echo "   kubectl port-forward svc/phishing-api-service 8000:8000 -n $NAMESPACE"
echo "   curl http://localhost:8000/api/v1/health"
echo ""
echo "2. View API logs:"
echo "   kubectl logs -f deployment/phishing-api -n $NAMESPACE"
echo ""
echo "3. Monitor pods:"
echo "   kubectl get pods -n $NAMESPACE -w"
echo ""
echo "4. Access the API via Ingress (if configured):"
echo "   curl https://$INGRESS_HOST/api/v1/health"
echo ""

print_info "Deployment completed successfully!"

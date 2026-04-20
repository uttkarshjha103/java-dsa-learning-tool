#!/bin/bash

# Kubernetes Cleanup Script for Phishing Detection System
# This script removes all deployed resources

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
NAMESPACE="phishing-detection"

echo -e "${RED}========================================${NC}"
echo -e "${RED}Phishing Detection System - Cleanup${NC}"
echo -e "${RED}========================================${NC}"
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

# Confirmation prompt
echo -e "${YELLOW}WARNING: This will delete all resources in the '$NAMESPACE' namespace!${NC}"
echo -e "${YELLOW}This includes:${NC}"
echo "  - All deployments and pods"
echo "  - All services"
echo "  - All persistent volumes and data"
echo "  - All configurations and secrets"
echo ""
read -p "Are you sure you want to continue? (yes/no): " -r
echo

if [[ ! $REPLY =~ ^[Yy][Ee][Ss]$ ]]; then
    print_info "Cleanup cancelled."
    exit 0
fi

# Check if kubectl is installed
if ! command -v kubectl &> /dev/null; then
    print_error "kubectl is not installed."
    exit 1
fi

# Check if namespace exists
if ! kubectl get namespace $NAMESPACE &> /dev/null; then
    print_warning "Namespace '$NAMESPACE' does not exist. Nothing to clean up."
    exit 0
fi

print_info "Starting cleanup process..."

# Delete CronJobs
print_info "Deleting CronJobs..."
kubectl delete -f cronjob-backup.yaml --ignore-not-found=true

# Delete ServiceMonitor (if exists)
print_info "Deleting ServiceMonitor..."
kubectl delete -f service-monitor.yaml --ignore-not-found=true

# Delete Ingress
print_info "Deleting Ingress..."
kubectl delete -f ingress.yaml --ignore-not-found=true

# Delete Pod Disruption Budgets
print_info "Deleting Pod Disruption Budgets..."
kubectl delete -f pod-disruption-budget.yaml --ignore-not-found=true

# Delete Network Policies
print_info "Deleting Network Policies..."
kubectl delete -f network-policy.yaml --ignore-not-found=true

# Delete HPA
print_info "Deleting Horizontal Pod Autoscaler..."
kubectl delete -f hpa.yaml --ignore-not-found=true

# Delete API Deployment
print_info "Deleting API Deployment..."
kubectl delete -f api-deployment.yaml --ignore-not-found=true

# Delete RBAC
print_info "Deleting RBAC resources..."
kubectl delete -f rbac.yaml --ignore-not-found=true

# Delete Redis
print_info "Deleting Redis..."
kubectl delete -f redis-deployment.yaml --ignore-not-found=true

# Delete MongoDB
print_info "Deleting MongoDB..."
kubectl delete -f mongodb-deployment.yaml --ignore-not-found=true

# Wait for pods to terminate
print_info "Waiting for pods to terminate..."
kubectl wait --for=delete pod -l app=phishing-api -n $NAMESPACE --timeout=60s || true
kubectl wait --for=delete pod -l app=mongodb -n $NAMESPACE --timeout=60s || true
kubectl wait --for=delete pod -l app=redis -n $NAMESPACE --timeout=60s || true

# Delete PVCs (this will delete all data!)
echo ""
print_warning "About to delete Persistent Volume Claims (this will DELETE ALL DATA!)"
read -p "Delete PVCs and all data? (yes/no): " -r
echo

if [[ $REPLY =~ ^[Yy][Ee][Ss]$ ]]; then
    print_info "Deleting Persistent Volume Claims..."
    kubectl delete -f persistent-volumes.yaml --ignore-not-found=true
else
    print_warning "Skipping PVC deletion. Data will be preserved."
fi

# Delete Secrets
print_info "Deleting Secrets..."
kubectl delete -f secrets.yaml --ignore-not-found=true

# Delete ConfigMaps
print_info "Deleting ConfigMaps..."
kubectl delete -f configmap.yaml --ignore-not-found=true

# Delete Namespace
echo ""
read -p "Delete namespace '$NAMESPACE'? (yes/no): " -r
echo

if [[ $REPLY =~ ^[Yy][Ee][Ss]$ ]]; then
    print_info "Deleting namespace..."
    kubectl delete namespace $NAMESPACE --ignore-not-found=true
    print_info "Waiting for namespace to be deleted..."
    kubectl wait --for=delete namespace/$NAMESPACE --timeout=120s || true
else
    print_warning "Namespace preserved."
fi

echo ""
print_info "Cleanup completed!"
echo ""
echo -e "${GREEN}Remaining resources in cluster:${NC}"
kubectl get all -n $NAMESPACE 2>/dev/null || echo "Namespace deleted or empty"

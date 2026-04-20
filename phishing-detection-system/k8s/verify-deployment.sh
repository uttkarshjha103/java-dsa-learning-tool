#!/bin/bash

# Script to verify Kubernetes deployment health
# Performs comprehensive checks on all components

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

NAMESPACE="phishing-detection"

print_info() {
    echo -e "${GREEN}✓${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

print_section() {
    echo ""
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}========================================${NC}"
}

# Check if kubectl is installed
if ! command -v kubectl &> /dev/null; then
    print_error "kubectl is not installed"
    exit 1
fi

# Check if namespace exists
if ! kubectl get namespace $NAMESPACE &> /dev/null; then
    print_error "Namespace '$NAMESPACE' does not exist"
    exit 1
fi

print_section "Deployment Verification"

# Check Pods
print_section "Pod Status"
PODS=$(kubectl get pods -n $NAMESPACE --no-headers)
if [ -z "$PODS" ]; then
    print_error "No pods found in namespace"
    exit 1
fi

echo "$PODS" | while read line; do
    POD_NAME=$(echo $line | awk '{print $1}')
    POD_STATUS=$(echo $line | awk '{print $3}')
    POD_READY=$(echo $line | awk '{print $2}')
    
    if [ "$POD_STATUS" == "Running" ]; then
        print_info "Pod $POD_NAME is $POD_STATUS ($POD_READY)"
    else
        print_warning "Pod $POD_NAME is $POD_STATUS ($POD_READY)"
    fi
done

# Check Services
print_section "Service Status"
SERVICES=$(kubectl get svc -n $NAMESPACE --no-headers)
echo "$SERVICES" | while read line; do
    SVC_NAME=$(echo $line | awk '{print $1}')
    SVC_TYPE=$(echo $line | awk '{print $2}')
    print_info "Service $SVC_NAME ($SVC_TYPE)"
done

# Check PVCs
print_section "Persistent Volume Claims"
PVCS=$(kubectl get pvc -n $NAMESPACE --no-headers)
echo "$PVCS" | while read line; do
    PVC_NAME=$(echo $line | awk '{print $1}')
    PVC_STATUS=$(echo $line | awk '{print $2}')
    PVC_SIZE=$(echo $line | awk '{print $4}')
    
    if [ "$PVC_STATUS" == "Bound" ]; then
        print_info "PVC $PVC_NAME is $PVC_STATUS ($PVC_SIZE)"
    else
        print_error "PVC $PVC_NAME is $PVC_STATUS"
    fi
done

# Check Deployments
print_section "Deployment Status"
DEPLOYMENTS=$(kubectl get deployments -n $NAMESPACE --no-headers)
echo "$DEPLOYMENTS" | while read line; do
    DEPLOY_NAME=$(echo $line | awk '{print $1}')
    DEPLOY_READY=$(echo $line | awk '{print $2}')
    
    if [[ $DEPLOY_READY == *"/"* ]]; then
        READY=$(echo $DEPLOY_READY | cut -d'/' -f1)
        DESIRED=$(echo $DEPLOY_READY | cut -d'/' -f2)
        
        if [ "$READY" == "$DESIRED" ]; then
            print_info "Deployment $DEPLOY_NAME is ready ($DEPLOY_READY)"
        else
            print_warning "Deployment $DEPLOY_NAME is not fully ready ($DEPLOY_READY)"
        fi
    fi
done

# Check HPA
print_section "Horizontal Pod Autoscaler"
if kubectl get hpa -n $NAMESPACE &> /dev/null; then
    HPA=$(kubectl get hpa -n $NAMESPACE --no-headers)
    echo "$HPA" | while read line; do
        HPA_NAME=$(echo $line | awk '{print $1}')
        HPA_REPLICAS=$(echo $line | awk '{print $4}')
        print_info "HPA $HPA_NAME: $HPA_REPLICAS replicas"
    done
else
    print_warning "No HPA configured"
fi

# Check Ingress
print_section "Ingress Status"
if kubectl get ingress -n $NAMESPACE &> /dev/null; then
    INGRESS=$(kubectl get ingress -n $NAMESPACE --no-headers)
    if [ -n "$INGRESS" ]; then
        echo "$INGRESS" | while read line; do
            ING_NAME=$(echo $line | awk '{print $1}')
            ING_HOST=$(echo $line | awk '{print $3}')
            print_info "Ingress $ING_NAME: $ING_HOST"
        done
    else
        print_warning "No ingress configured"
    fi
else
    print_warning "No ingress configured"
fi

# Test API Health Endpoint
print_section "API Health Check"
API_POD=$(kubectl get pods -n $NAMESPACE -l app=phishing-api --no-headers | head -n 1 | awk '{print $1}')

if [ -n "$API_POD" ]; then
    print_info "Testing health endpoint on pod: $API_POD"
    
    HEALTH_CHECK=$(kubectl exec -n $NAMESPACE $API_POD -- curl -s http://localhost:8000/api/v1/health 2>/dev/null || echo "failed")
    
    if [[ $HEALTH_CHECK == *"healthy"* ]] || [[ $HEALTH_CHECK == *"ok"* ]]; then
        print_info "API health check passed"
        echo "Response: $HEALTH_CHECK"
    else
        print_error "API health check failed"
        echo "Response: $HEALTH_CHECK"
    fi
else
    print_error "No API pod found"
fi

# Test MongoDB Connection
print_section "MongoDB Connection Test"
MONGO_POD=$(kubectl get pods -n $NAMESPACE -l app=mongodb --no-headers | head -n 1 | awk '{print $1}')

if [ -n "$MONGO_POD" ]; then
    print_info "Testing MongoDB connection on pod: $MONGO_POD"
    
    MONGO_TEST=$(kubectl exec -n $NAMESPACE $MONGO_POD -- mongosh --eval "db.adminCommand('ping')" --quiet 2>/dev/null || echo "failed")
    
    if [[ $MONGO_TEST == *"ok"* ]]; then
        print_info "MongoDB connection successful"
    else
        print_error "MongoDB connection failed"
    fi
else
    print_error "No MongoDB pod found"
fi

# Test Redis Connection
print_section "Redis Connection Test"
REDIS_POD=$(kubectl get pods -n $NAMESPACE -l app=redis --no-headers | head -n 1 | awk '{print $1}')

if [ -n "$REDIS_POD" ]; then
    print_info "Testing Redis connection on pod: $REDIS_POD"
    
    REDIS_PASSWORD=$(kubectl get secret redis-secrets -n $NAMESPACE -o jsonpath='{.data.REDIS_PASSWORD}' | base64 -d)
    REDIS_TEST=$(kubectl exec -n $NAMESPACE $REDIS_POD -- redis-cli -a "$REDIS_PASSWORD" ping 2>/dev/null || echo "failed")
    
    if [[ $REDIS_TEST == "PONG" ]]; then
        print_info "Redis connection successful"
    else
        print_error "Redis connection failed"
    fi
else
    print_error "No Redis pod found"
fi

# Check Resource Usage
print_section "Resource Usage"
kubectl top pods -n $NAMESPACE 2>/dev/null || print_warning "Metrics server not available"

# Check Recent Events
print_section "Recent Events (Last 10)"
kubectl get events -n $NAMESPACE --sort-by='.lastTimestamp' | tail -n 10

# Summary
print_section "Verification Summary"

TOTAL_PODS=$(kubectl get pods -n $NAMESPACE --no-headers | wc -l)
RUNNING_PODS=$(kubectl get pods -n $NAMESPACE --no-headers | grep "Running" | wc -l)
READY_DEPLOYMENTS=$(kubectl get deployments -n $NAMESPACE --no-headers | awk '{print $2}' | grep -c "/" || echo "0")

echo ""
echo -e "Total Pods: ${GREEN}$TOTAL_PODS${NC}"
echo -e "Running Pods: ${GREEN}$RUNNING_PODS${NC}"
echo -e "Ready Deployments: ${GREEN}$READY_DEPLOYMENTS${NC}"
echo ""

if [ "$TOTAL_PODS" -eq "$RUNNING_PODS" ]; then
    print_info "All pods are running!"
else
    print_warning "Some pods are not running. Check pod status above."
fi

echo ""
print_section "Quick Access Commands"
echo ""
echo "View API logs:"
echo "  kubectl logs -f deployment/phishing-api -n $NAMESPACE"
echo ""
echo "Port forward to API:"
echo "  kubectl port-forward svc/phishing-api-service 8000:8000 -n $NAMESPACE"
echo ""
echo "Execute shell in API pod:"
echo "  kubectl exec -it deployment/phishing-api -n $NAMESPACE -- /bin/bash"
echo ""
echo "View all resources:"
echo "  kubectl get all -n $NAMESPACE"
echo ""

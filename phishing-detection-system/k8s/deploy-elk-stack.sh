#!/bin/bash
set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Deploying ELK Stack for Phishing Detection${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""

# Check if namespace exists
if ! kubectl get namespace phishing-detection &> /dev/null; then
    echo -e "${YELLOW}Creating namespace phishing-detection...${NC}"
    kubectl create namespace phishing-detection
else
    echo -e "${GREEN}Namespace phishing-detection already exists${NC}"
fi

# Deploy Elasticsearch
echo -e "${YELLOW}Deploying Elasticsearch...${NC}"
kubectl apply -f elasticsearch-deployment.yaml
echo -e "${GREEN}✓ Elasticsearch deployed${NC}"
echo ""

# Wait for Elasticsearch to be ready
echo -e "${YELLOW}Waiting for Elasticsearch to be ready (this may take a few minutes)...${NC}"
kubectl wait --for=condition=ready pod -l app=elasticsearch -n phishing-detection --timeout=300s || {
    echo -e "${RED}Elasticsearch pods failed to become ready${NC}"
    echo -e "${YELLOW}Checking pod status:${NC}"
    kubectl get pods -n phishing-detection -l app=elasticsearch
    echo -e "${YELLOW}Checking pod logs:${NC}"
    kubectl logs -n phishing-detection -l app=elasticsearch --tail=50
    exit 1
}
echo -e "${GREEN}✓ Elasticsearch is ready${NC}"
echo ""

# Deploy Logstash
echo -e "${YELLOW}Deploying Logstash...${NC}"
kubectl apply -f logstash-deployment.yaml
echo -e "${GREEN}✓ Logstash deployed${NC}"
echo ""

# Wait for Logstash to be ready
echo -e "${YELLOW}Waiting for Logstash to be ready...${NC}"
kubectl wait --for=condition=ready pod -l app=logstash -n phishing-detection --timeout=180s || {
    echo -e "${RED}Logstash pods failed to become ready${NC}"
    echo -e "${YELLOW}Checking pod status:${NC}"
    kubectl get pods -n phishing-detection -l app=logstash
    exit 1
}
echo -e "${GREEN}✓ Logstash is ready${NC}"
echo ""

# Deploy Kibana
echo -e "${YELLOW}Deploying Kibana...${NC}"
kubectl apply -f kibana-deployment.yaml
echo -e "${GREEN}✓ Kibana deployed${NC}"
echo ""

# Wait for Kibana to be ready
echo -e "${YELLOW}Waiting for Kibana to be ready...${NC}"
kubectl wait --for=condition=ready pod -l app=kibana -n phishing-detection --timeout=300s || {
    echo -e "${RED}Kibana pod failed to become ready${NC}"
    echo -e "${YELLOW}Checking pod status:${NC}"
    kubectl get pods -n phishing-detection -l app=kibana
    exit 1
}
echo -e "${GREEN}✓ Kibana is ready${NC}"
echo ""

# Deploy Filebeat
echo -e "${YELLOW}Deploying Filebeat DaemonSet...${NC}"
kubectl apply -f filebeat-daemonset.yaml
echo -e "${GREEN}✓ Filebeat deployed${NC}"
echo ""

# Wait for Filebeat to be ready
echo -e "${YELLOW}Waiting for Filebeat to be ready...${NC}"
sleep 10
kubectl get daemonset filebeat -n phishing-detection
echo -e "${GREEN}✓ Filebeat is running${NC}"
echo ""

# Setup ILM policies and index templates
echo -e "${YELLOW}Setting up Index Lifecycle Management policies...${NC}"
kubectl apply -f elasticsearch-ilm-policy.yaml
echo -e "${GREEN}✓ ILM setup job created${NC}"
echo ""

# Wait for ILM setup job to complete
echo -e "${YELLOW}Waiting for ILM setup to complete...${NC}"
kubectl wait --for=condition=complete job/elasticsearch-ilm-setup -n phishing-detection --timeout=120s || {
    echo -e "${RED}ILM setup job failed${NC}"
    echo -e "${YELLOW}Checking job logs:${NC}"
    kubectl logs -n phishing-detection job/elasticsearch-ilm-setup
    exit 1
}
echo -e "${GREEN}✓ ILM policies and index templates configured${NC}"
echo ""

# Display deployment status
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}ELK Stack Deployment Complete!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo -e "${YELLOW}Deployment Status:${NC}"
kubectl get pods -n phishing-detection -l 'app in (elasticsearch,logstash,kibana,filebeat)'
echo ""

# Get Kibana service details
echo -e "${YELLOW}Kibana Access:${NC}"
KIBANA_PORT=$(kubectl get svc kibana -n phishing-detection -o jsonpath='{.spec.ports[0].port}')
echo "  Service: kibana.phishing-detection.svc.cluster.local:${KIBANA_PORT}"
echo ""
echo "  To access Kibana locally, run:"
echo -e "  ${GREEN}kubectl port-forward -n phishing-detection svc/kibana 5601:5601${NC}"
echo "  Then open: http://localhost:5601"
echo ""

# Get Elasticsearch service details
echo -e "${YELLOW}Elasticsearch Access:${NC}"
ES_PORT=$(kubectl get svc elasticsearch -n phishing-detection -o jsonpath='{.spec.ports[0].port}')
echo "  Service: elasticsearch.phishing-detection.svc.cluster.local:${ES_PORT}"
echo ""
echo "  To access Elasticsearch locally, run:"
echo -e "  ${GREEN}kubectl port-forward -n phishing-detection svc/elasticsearch 9200:9200${NC}"
echo ""

echo -e "${YELLOW}Next Steps:${NC}"
echo "  1. Access Kibana and create index patterns for:"
echo "     - phishing-detection-api-*"
echo "     - phishing-detection-errors-*"
echo "     - phishing-detection-detection-*"
echo "     - phishing-detection-external-*"
echo "  2. Import dashboard configurations from kibana-dashboards.json"
echo "  3. Configure alerts and notifications"
echo "  4. Review log retention policies (currently set to 90 days)"
echo ""

echo -e "${GREEN}Deployment successful!${NC}"

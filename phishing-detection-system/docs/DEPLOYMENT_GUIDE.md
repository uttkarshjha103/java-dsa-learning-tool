# Phishing Detection System - Deployment Guide

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Local Development Setup](#local-development-setup)
3. [Docker Deployment](#docker-deployment)
4. [Kubernetes Deployment](#kubernetes-deployment)
5. [AWS Deployment](#aws-deployment)
6. [Configuration](#configuration)
7. [Database Setup](#database-setup)
8. [Security Setup](#security-setup)
9. [Monitoring Setup](#monitoring-setup)
10. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### System Requirements

**Minimum Requirements**:
- CPU: 4 cores
- RAM: 8GB
- Disk: 50GB
- OS: Linux (Ubuntu 20.04+), macOS, or Windows with WSL2

**Recommended Requirements**:
- CPU: 8 cores
- RAM: 16GB
- Disk: 100GB SSD
- OS: Linux (Ubuntu 22.04)

### Software Dependencies

**Required**:
- Docker 20.10+
- Docker Compose 2.0+
- Python 3.9+
- Node.js 16+ (for browser extension)
- Git

**Optional** (for Kubernetes deployment):
- kubectl 1.24+
- Helm 3.0+
- AWS CLI 2.0+ (for AWS deployment)

### API Keys & Credentials

Before deployment, obtain the following:

1. **Google Gemini API Key**
   - Sign up at: https://makersuite.google.com/app/apikey
   - Required for NLP detection

2. **MISP API Key** (Optional)
   - Set up MISP instance or use public instance
   - Required for threat intelligence

3. **AlienVault OTX API Key** (Optional)
   - Sign up at: https://otx.alienvault.com/
   - Required for threat intelligence

4. **MongoDB Connection String**
   - Local: `mongodb://localhost:27017`
   - Cloud: MongoDB Atlas connection string

5. **Redis Connection String**
   - Local: `redis://localhost:6379`
   - Cloud: Redis Cloud connection string

---

## Local Development Setup

### Step 1: Clone Repository

```bash
git clone https://github.com/your-org/phishing-detection-system.git
cd phishing-detection-system
```

### Step 2: Create Environment File

```bash
cp .env.example .env
```

Edit `.env` with your configuration:

```bash
# API Configuration
HOST=0.0.0.0
PORT=8000
WORKERS=4
LOG_LEVEL=INFO

# Database
MONGODB_URL=mongodb://localhost:27017
MONGODB_DB_NAME=phishing_detection
REDIS_URL=redis://localhost:6379

# API Keys
GEMINI_API_KEY=your_gemini_api_key_here
MISP_API_KEY=your_misp_api_key_here
MISP_URL=https://your-misp-instance.com
OTX_API_KEY=your_otx_api_key_here

# Security
SECRET_KEY=your_secret_key_here_min_32_chars
JWT_SECRET_KEY=your_jwt_secret_key_here

# CORS
CORS_ORIGINS=["http://localhost:3000","http://localhost:8080"]

# Threat Feed Scheduler
THREAT_FEED_SCHEDULER_ENABLED=true
MISP_SYNC_INTERVAL_HOURS=6
OTX_SYNC_INTERVAL_HOURS=6
```

### Step 3: Install Python Dependencies

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Linux/macOS:
source venv/bin/activate
# On Windows:
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Step 4: Start Dependencies

```bash
# Start MongoDB and Redis using Docker
docker-compose up -d mongodb redis
```

### Step 5: Initialize Database

```bash
# Run database initialization script
python scripts/init_db.py
```

### Step 6: Start API Server

```bash
# Development mode with auto-reload
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Production mode
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Step 7: Verify Installation

```bash
# Check health endpoint
curl http://localhost:8000/health

# Expected response:
# {"status":"healthy","timestamp":"2026-04-13T10:30:00Z","version":"0.1.0"}
```

### Step 8: Access API Documentation

Open your browser and navigate to:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

---

## Docker Deployment

### Quick Start with Docker Compose

```bash
# Build and start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop all services
docker-compose down

# Stop and remove volumes
docker-compose down -v
```

### Docker Compose Configuration

The `docker-compose.yml` includes:
- API service (FastAPI backend)
- MongoDB (database)
- Redis (cache)
- Nginx (reverse proxy)

### Custom Docker Build

```bash
# Build API image
docker build -t phishing-detection-api:latest .

# Build with specific tag
docker build -t phishing-detection-api:v1.0.0 .

# Run container
docker run -d \
  --name phishing-api \
  -p 8000:8000 \
  --env-file .env \
  phishing-detection-api:latest
```

### Docker Compose Services

**API Service**:
```yaml
api:
  build: .
  ports:
    - "8000:8000"
  environment:
    - MONGODB_URL=mongodb://mongodb:27017
    - REDIS_URL=redis://redis:6379
  depends_on:
    - mongodb
    - redis
  restart: unless-stopped
```

**MongoDB Service**:
```yaml
mongodb:
  image: mongo:6.0
  ports:
    - "27017:27017"
  volumes:
    - mongodb_data:/data/db
  restart: unless-stopped
```

**Redis Service**:
```yaml
redis:
  image: redis:7.0
  ports:
    - "6379:6379"
  volumes:
    - redis_data:/data
  restart: unless-stopped
```

### Production Docker Compose

For production, use `docker-compose.prod.yml`:

```bash
# Start production stack
docker-compose -f docker-compose.prod.yml up -d

# Scale API service
docker-compose -f docker-compose.prod.yml up -d --scale api=3
```

---

## Kubernetes Deployment

### Prerequisites

- Kubernetes cluster (1.24+)
- kubectl configured
- Helm 3.0+ (optional)

### Step 1: Create Namespace

```bash
kubectl create namespace phishing-detection
```

### Step 2: Create Secrets

```bash
# Create secret for API keys
kubectl create secret generic api-keys \
  --from-literal=gemini-api-key=YOUR_GEMINI_KEY \
  --from-literal=misp-api-key=YOUR_MISP_KEY \
  --from-literal=otx-api-key=YOUR_OTX_KEY \
  --from-literal=secret-key=YOUR_SECRET_KEY \
  --from-literal=jwt-secret-key=YOUR_JWT_SECRET \
  -n phishing-detection

# Create secret for database credentials
kubectl create secret generic db-credentials \
  --from-literal=mongodb-url=mongodb://mongodb:27017 \
  --from-literal=redis-url=redis://redis:6379 \
  -n phishing-detection
```

### Step 3: Deploy MongoDB

```bash
kubectl apply -f k8s/mongodb-deployment.yaml -n phishing-detection
```

### Step 4: Deploy Redis

```bash
kubectl apply -f k8s/redis-deployment.yaml -n phishing-detection
```

### Step 5: Deploy API

```bash
kubectl apply -f k8s/api-deployment.yaml -n phishing-detection
```

### Step 6: Deploy Ingress

```bash
kubectl apply -f k8s/ingress.yaml -n phishing-detection
```

### Step 7: Verify Deployment

```bash
# Check pod status
kubectl get pods -n phishing-detection

# Check services
kubectl get svc -n phishing-detection

# Check ingress
kubectl get ingress -n phishing-detection

# View logs
kubectl logs -f deployment/api -n phishing-detection
```

### Using Helm (Alternative)

```bash
# Add Helm repository (if available)
helm repo add phishing-detection https://charts.phishing-detection.com
helm repo update

# Install chart
helm install phishing-detection phishing-detection/phishing-detection \
  --namespace phishing-detection \
  --create-namespace \
  --set api.replicas=3 \
  --set mongodb.persistence.size=100Gi \
  --set redis.persistence.size=20Gi

# Upgrade deployment
helm upgrade phishing-detection phishing-detection/phishing-detection \
  --namespace phishing-detection \
  --set api.image.tag=v1.1.0

# Uninstall
helm uninstall phishing-detection -n phishing-detection
```

### Auto-scaling Configuration

```bash
# Apply HPA (Horizontal Pod Autoscaler)
kubectl apply -f k8s/hpa.yaml -n phishing-detection

# Check HPA status
kubectl get hpa -n phishing-detection
```

---

## AWS Deployment

### Architecture Overview

```
Internet → ALB → EKS Cluster → Pods
                      ↓
                 DocumentDB (MongoDB)
                      ↓
                 ElastiCache (Redis)
```

### Step 1: Set Up AWS Infrastructure

**Using AWS CLI**:

```bash
# Create VPC
aws ec2 create-vpc --cidr-block 10.0.0.0/16

# Create EKS cluster
aws eks create-cluster \
  --name phishing-detection-cluster \
  --role-arn arn:aws:iam::ACCOUNT_ID:role/eks-service-role \
  --resources-vpc-config subnetIds=subnet-xxx,subnet-yyy

# Create DocumentDB cluster
aws docdb create-db-cluster \
  --db-cluster-identifier phishing-detection-db \
  --engine docdb \
  --master-username admin \
  --master-user-password YOUR_PASSWORD

# Create ElastiCache cluster
aws elasticache create-cache-cluster \
  --cache-cluster-id phishing-detection-cache \
  --engine redis \
  --cache-node-type cache.t3.medium \
  --num-cache-nodes 1
```

**Using Terraform** (Recommended):

```bash
cd terraform/aws

# Initialize Terraform
terraform init

# Plan deployment
terraform plan -out=tfplan

# Apply deployment
terraform apply tfplan
```

### Step 2: Configure kubectl for EKS

```bash
# Update kubeconfig
aws eks update-kubeconfig \
  --name phishing-detection-cluster \
  --region us-east-1
```

### Step 3: Deploy to EKS

Follow the Kubernetes deployment steps above, but update connection strings:

```bash
# Update secrets with AWS endpoints
kubectl create secret generic db-credentials \
  --from-literal=mongodb-url=mongodb://admin:password@docdb-endpoint:27017 \
  --from-literal=redis-url=redis://elasticache-endpoint:6379 \
  -n phishing-detection
```

### Step 4: Set Up Load Balancer

```bash
# Install AWS Load Balancer Controller
helm repo add eks https://aws.github.io/eks-charts
helm install aws-load-balancer-controller eks/aws-load-balancer-controller \
  -n kube-system \
  --set clusterName=phishing-detection-cluster

# Apply ingress with ALB annotations
kubectl apply -f k8s/ingress-aws.yaml -n phishing-detection
```

### Step 5: Configure Auto-scaling

```bash
# Install Cluster Autoscaler
kubectl apply -f https://raw.githubusercontent.com/kubernetes/autoscaler/master/cluster-autoscaler/cloudprovider/aws/examples/cluster-autoscaler-autodiscover.yaml

# Configure node groups for auto-scaling
aws eks update-nodegroup-config \
  --cluster-name phishing-detection-cluster \
  --nodegroup-name standard-workers \
  --scaling-config minSize=2,maxSize=10,desiredSize=3
```

### Step 6: Set Up Monitoring

```bash
# Install CloudWatch Container Insights
kubectl apply -f https://raw.githubusercontent.com/aws-samples/amazon-cloudwatch-container-insights/latest/k8s-deployment-manifest-templates/deployment-mode/daemonset/container-insights-monitoring/quickstart/cwagent-fluentd-quickstart.yaml
```

---

## Configuration

### Environment Variables

**Required Variables**:

| Variable | Description | Example |
|----------|-------------|---------|
| `MONGODB_URL` | MongoDB connection string | `mongodb://localhost:27017` |
| `REDIS_URL` | Redis connection string | `redis://localhost:6379` |
| `GEMINI_API_KEY` | Google Gemini API key | `AIza...` |
| `SECRET_KEY` | Application secret key | `min-32-char-random-string` |

**Optional Variables**:

| Variable | Description | Default |
|----------|-------------|---------|
| `HOST` | API host | `0.0.0.0` |
| `PORT` | API port | `8000` |
| `WORKERS` | Number of workers | `4` |
| `LOG_LEVEL` | Logging level | `INFO` |
| `MISP_API_KEY` | MISP API key | `None` |
| `OTX_API_KEY` | OTX API key | `None` |

### Configuration Files

**config.py**:
```python
from pydantic import BaseSettings

class Settings(BaseSettings):
    # API Configuration
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    WORKERS: int = 4
    
    # Database
    MONGODB_URL: str
    MONGODB_DB_NAME: str = "phishing_detection"
    REDIS_URL: str
    
    # API Keys
    GEMINI_API_KEY: str
    MISP_API_KEY: str = None
    OTX_API_KEY: str = None
    
    # Security
    SECRET_KEY: str
    JWT_SECRET_KEY: str
    
    class Config:
        env_file = ".env"
```

---

## Database Setup

### MongoDB Initialization

```bash
# Connect to MongoDB
mongosh mongodb://localhost:27017

# Create database
use phishing_detection

# Create collections
db.createCollection("url_analyses")
db.createCollection("email_analyses")
db.createCollection("domain_reputation")
db.createCollection("user_feedback")
db.createCollection("threat_indicators")

# Create indexes
db.url_analyses.createIndex({ "url": 1, "timestamp": -1 })
db.email_analyses.createIndex({ "sender": 1, "timestamp": -1 })
db.domain_reputation.createIndex({ "domain": 1 })
db.threat_indicators.createIndex({ "indicator_value": 1, "indicator_type": 1 })

# Create TTL indexes
db.url_analyses.createIndex({ "timestamp": 1 }, { expireAfterSeconds: 7776000 })  # 90 days
db.email_analyses.createIndex({ "timestamp": 1 }, { expireAfterSeconds: 7776000 })
```

### Redis Configuration

```bash
# Connect to Redis
redis-cli

# Set configuration
CONFIG SET maxmemory 2gb
CONFIG SET maxmemory-policy allkeys-lru

# Save configuration
CONFIG REWRITE
```

### Database Backup

```bash
# MongoDB backup
mongodump --uri="mongodb://localhost:27017" --out=/backup/mongodb

# MongoDB restore
mongorestore --uri="mongodb://localhost:27017" /backup/mongodb

# Redis backup
redis-cli SAVE

# Redis restore
cp /backup/dump.rdb /var/lib/redis/dump.rdb
redis-cli SHUTDOWN
redis-server
```

---

## Security Setup

### SSL/TLS Configuration

**Generate Self-Signed Certificate** (Development):

```bash
openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365 -nodes
```

**Use Let's Encrypt** (Production):

```bash
# Install certbot
sudo apt-get install certbot

# Obtain certificate
sudo certbot certonly --standalone -d api.yourdomain.com

# Certificate location
# /etc/letsencrypt/live/api.yourdomain.com/fullchain.pem
# /etc/letsencrypt/live/api.yourdomain.com/privkey.pem
```

### Firewall Configuration

```bash
# Allow HTTP/HTTPS
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp

# Allow API port (if not behind reverse proxy)
sudo ufw allow 8000/tcp

# Allow MongoDB (only from API servers)
sudo ufw allow from 10.0.1.0/24 to any port 27017

# Allow Redis (only from API servers)
sudo ufw allow from 10.0.1.0/24 to any port 6379

# Enable firewall
sudo ufw enable
```

### API Key Management

```bash
# Generate API key
python -c "import secrets; print(secrets.token_urlsafe(32))"

# Store in database
mongosh mongodb://localhost:27017/phishing_detection
db.api_keys.insertOne({
  "key_hash": "hashed_key",
  "user_id": "user123",
  "created_at": new Date(),
  "expires_at": new Date(Date.now() + 365*24*60*60*1000)
})
```

---

## Monitoring Setup

### Prometheus Configuration

```yaml
# prometheus.yml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'phishing-detection-api'
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: '/metrics'
```

### Grafana Dashboard

```bash
# Install Grafana
docker run -d -p 3000:3000 grafana/grafana

# Access Grafana
# URL: http://localhost:3000
# Default credentials: admin/admin

# Add Prometheus data source
# Configuration → Data Sources → Add Prometheus
# URL: http://prometheus:9090
```

### ELK Stack Setup

```bash
# Start ELK stack
docker-compose -f docker-compose.elk.yml up -d

# Access Kibana
# URL: http://localhost:5601

# Create index pattern
# Management → Index Patterns → Create
# Pattern: phishing-detection-*
```

### Health Check Monitoring

```bash
# Simple health check script
#!/bin/bash
while true; do
  response=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/health)
  if [ $response -ne 200 ]; then
    echo "API is down! Status: $response"
    # Send alert
  fi
  sleep 60
done
```

---

## Troubleshooting

### Common Issues

**Issue 1: API won't start**

```bash
# Check logs
docker-compose logs api

# Common causes:
# - Missing environment variables
# - Database connection failure
# - Port already in use

# Solutions:
# - Verify .env file
# - Check database connectivity
# - Change port in docker-compose.yml
```

**Issue 2: Database connection timeout**

```bash
# Check MongoDB status
docker-compose ps mongodb

# Test connection
mongosh mongodb://localhost:27017

# Solutions:
# - Restart MongoDB: docker-compose restart mongodb
# - Check firewall rules
# - Verify connection string
```

**Issue 3: High memory usage**

```bash
# Check container stats
docker stats

# Solutions:
# - Increase container memory limit
# - Optimize Redis maxmemory
# - Scale horizontally
```

**Issue 4: Slow API response**

```bash
# Check metrics
curl http://localhost:8000/metrics | grep http_request_duration

# Solutions:
# - Check database indexes
# - Increase Redis cache size
# - Scale API workers
# - Enable caching
```

### Debug Mode

```bash
# Enable debug logging
export LOG_LEVEL=DEBUG

# Run with debug mode
uvicorn app.main:app --reload --log-level debug
```

### Performance Tuning

```bash
# Increase worker processes
export WORKERS=8

# Increase database connection pool
export MONGODB_MAX_POOL_SIZE=100

# Increase Redis connections
export REDIS_MAX_CONNECTIONS=50
```

---

## Maintenance

### Regular Tasks

**Daily**:
- Check health endpoints
- Review error logs
- Monitor disk space

**Weekly**:
- Review performance metrics
- Check database size
- Update threat intelligence feeds

**Monthly**:
- Update dependencies
- Review security logs
- Backup databases
- Rotate API keys

### Upgrade Procedure

```bash
# 1. Backup databases
./scripts/backup.sh

# 2. Pull latest code
git pull origin main

# 3. Update dependencies
pip install -r requirements.txt --upgrade

# 4. Run migrations (if any)
python scripts/migrate.py

# 5. Restart services
docker-compose restart api

# 6. Verify deployment
curl http://localhost:8000/health
```

---

## Support

For deployment issues:
- Documentation: https://docs.phishing-detection.com
- GitHub Issues: https://github.com/your-org/phishing-detection-system/issues
- Email: support@phishing-detection.com

---

**Document Version**: 1.0
**Last Updated**: 2026-04-13

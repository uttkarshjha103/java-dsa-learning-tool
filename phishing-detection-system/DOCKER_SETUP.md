# Docker Setup Guide - Phishing Detection System

## Overview

This guide covers the Docker containerization setup for the Phishing Detection System, including all services and deployment configurations.

## Architecture

The system consists of the following containerized services:

1. **FastAPI Backend** - Main detection API (Python 3.11)
2. **MongoDB** - Database for storing analysis results and threat data
3. **Redis** - Caching layer for domain reputation and results
4. **Browser Extension** - Chrome extension (optional build container)

## Available Docker Files

### Backend API

- `Dockerfile` - Development/testing image with all dependencies
- `Dockerfile.prod` - Production-optimized image with security hardening

### Browser Extension

- `Dockerfile` - Full build with Nginx for serving static files
- `Dockerfile.build` - Lightweight build-only container

### Docker Compose Files

- `docker-compose.yml` - Development environment
- `docker-compose.prod.yml` - Production environment with resource limits
- `docker-compose.ci.yml` - CI/CD testing environment

## Quick Start

### Development Environment

```bash
# 1. Copy environment file
cp .env.example .env

# 2. Edit .env and add your API keys
nano .env

# 3. Build and start all services
docker-compose up -d

# 4. Check service health
docker-compose ps

# 5. View logs
docker-compose logs -f api

# 6. Stop services
docker-compose down
```

### Production Environment

```bash
# 1. Set production environment variables
export MONGODB_PASSWORD="secure-password"
export REDIS_PASSWORD="secure-password"
export SECRET_KEY="your-secret-key"
export GEMINI_API_KEY="your-api-key"

# 2. Build production images
docker-compose -f docker-compose.prod.yml build

# 3. Start services
docker-compose -f docker-compose.prod.yml up -d

# 4. Verify health
docker-compose -f docker-compose.prod.yml ps
```

## Service Details

### FastAPI Backend

**Image Size**: ~800MB (development), ~600MB (production)

**Exposed Ports**:
- 8000 - API endpoint

**Environment Variables**:
```bash
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=WARNING
MONGODB_URL=mongodb://admin:password@mongodb:27017
REDIS_URL=redis://:password@redis:6379/0
GEMINI_API_KEY=your-key
MISP_URL=https://misp.example.com
MISP_API_KEY=your-key
OTX_API_KEY=your-key
SECRET_KEY=your-secret
WORKERS=4
```

**Health Check**:
```bash
curl http://localhost:8000/api/v1/health
```

**Resource Limits** (Production):
- CPU: 2 cores (limit), 1 core (reservation)
- Memory: 4GB (limit), 2GB (reservation)

### MongoDB

**Image**: mongo:7.0

**Exposed Ports**:
- 27017 - MongoDB port

**Volumes**:
- `mongodb_data` - Database files
- `mongodb_config` - Configuration
- `mongodb_backup` - Backup location (production)

**Initialization**:
The `scripts/mongo-init.js` script runs on first startup to:
- Create collections with validation schemas
- Create performance indexes
- Set up initial database structure

**Backup**:
```bash
# Backup database
docker exec phishing-mongodb-prod mongodump \
  --username admin \
  --password $MONGODB_PASSWORD \
  --authenticationDatabase admin \
  --out /backup/$(date +%Y%m%d)

# Restore database
docker exec phishing-mongodb-prod mongorestore \
  --username admin \
  --password $MONGODB_PASSWORD \
  --authenticationDatabase admin \
  /backup/20240101
```

### Redis

**Image**: redis:7-alpine

**Exposed Ports**:
- 6379 - Redis port

**Configuration**:
- Development: `scripts/redis.conf`
- Production: `scripts/redis-prod.conf`

**Features**:
- AOF persistence enabled
- LRU eviction policy
- 512MB memory limit (dev), 2GB (prod)
- Slow query logging
- Latency monitoring

**CLI Access**:
```bash
# Development
docker exec -it phishing-redis redis-cli

# Production (with password)
docker exec -it phishing-redis-prod redis-cli -a $REDIS_PASSWORD
```

### Browser Extension Builder

**Build Only**:
```bash
# Build extension
docker-compose --profile build up extension-builder

# Extract built files
docker cp phishing-extension-builder:/build/dist ./extension-dist
```

## Building Images

### Build All Images

```bash
# Development
docker-compose build

# Production
docker-compose -f docker-compose.prod.yml build

# With no cache
docker-compose build --no-cache
```

### Build Specific Service

```bash
# Build API only
docker-compose build api

# Build with specific tag
docker build -t phishing-api:v1.0.0 -f Dockerfile .
```

### Multi-Stage Build Benefits

The Dockerfiles use multi-stage builds to:
- Reduce final image size by 40-50%
- Separate build dependencies from runtime
- Improve security by minimizing attack surface
- Speed up subsequent builds with layer caching

## Image Optimization

### Size Optimization

1. **Multi-stage builds** - Separate builder and runtime stages
2. **Alpine base images** - Smaller base images where possible
3. **Layer caching** - Ordered COPY commands for better caching
4. **Cleanup** - Remove unnecessary files and caches
5. **.dockerignore** - Exclude unnecessary files from context

### Security Hardening

1. **Non-root user** - All containers run as non-root user
2. **Read-only filesystem** - Where applicable
3. **No secrets in images** - Use environment variables
4. **Minimal base images** - Reduce attack surface
5. **Security scanning** - Regular vulnerability scans

## Health Checks

All services include health checks:

```yaml
# API Health Check
healthcheck:
  test: ["CMD", "curl", "-f", "http://localhost:8000/api/v1/health"]
  interval: 30s
  timeout: 10s
  retries: 3
  start_period: 10s

# MongoDB Health Check
healthcheck:
  test: echo 'db.runCommand("ping").ok' | mongosh localhost:27017/test --quiet
  interval: 10s
  timeout: 5s
  retries: 5

# Redis Health Check
healthcheck:
  test: ["CMD", "redis-cli", "ping"]
  interval: 10s
  timeout: 5s
  retries: 5
```

## Networking

### Development Network

```yaml
networks:
  phishing-network:
    driver: bridge
    ipam:
      config:
        - subnet: 172.20.0.0/16
```

### Service Communication

Services communicate using service names:
- API → MongoDB: `mongodb://mongodb:27017`
- API → Redis: `redis://redis:6379`

## Volumes

### Persistent Data

```yaml
volumes:
  mongodb_data:      # Database files
  mongodb_config:    # MongoDB configuration
  redis_data:        # Redis persistence
  api_logs:          # Application logs
  api_data:          # Application data
  api_screenshots:   # Screenshot storage
```

### Volume Management

```bash
# List volumes
docker volume ls

# Inspect volume
docker volume inspect phishing-detection-system_mongodb_data

# Backup volume
docker run --rm -v phishing-detection-system_mongodb_data:/data \
  -v $(pwd):/backup alpine tar czf /backup/mongodb-backup.tar.gz /data

# Restore volume
docker run --rm -v phishing-detection-system_mongodb_data:/data \
  -v $(pwd):/backup alpine tar xzf /backup/mongodb-backup.tar.gz -C /

# Remove unused volumes
docker volume prune
```

## Logging

### Log Configuration

Production logging uses JSON format with rotation:

```yaml
logging:
  driver: "json-file"
  options:
    max-size: "10m"
    max-file: "3"
```

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f api

# Last 100 lines
docker-compose logs --tail=100 api

# Since timestamp
docker-compose logs --since 2024-01-01T00:00:00 api
```

## Monitoring

### Container Stats

```bash
# Real-time stats
docker stats

# Specific container
docker stats phishing-api
```

### Resource Usage

```bash
# Disk usage
docker system df

# Detailed disk usage
docker system df -v
```

## Troubleshooting

### Common Issues

**1. Container won't start**
```bash
# Check logs
docker-compose logs api

# Check container status
docker-compose ps

# Inspect container
docker inspect phishing-api
```

**2. Database connection failed**
```bash
# Check MongoDB is running
docker-compose ps mongodb

# Test connection
docker exec phishing-api curl mongodb:27017

# Check MongoDB logs
docker-compose logs mongodb
```

**3. Out of memory**
```bash
# Check memory usage
docker stats

# Increase memory limits in docker-compose.prod.yml
deploy:
  resources:
    limits:
      memory: 8G
```

**4. Port already in use**
```bash
# Find process using port
lsof -i :8000

# Change port in docker-compose.yml
ports:
  - "8001:8000"
```

### Debug Mode

```bash
# Run with debug output
docker-compose up

# Run specific command in container
docker-compose run --rm api python -c "import sys; print(sys.version)"

# Shell access
docker-compose exec api /bin/bash
```

## CI/CD Integration

### GitHub Actions Example

```yaml
name: Build and Test

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Build images
        run: docker-compose -f docker-compose.ci.yml build
      
      - name: Start services
        run: docker-compose -f docker-compose.ci.yml up -d
      
      - name: Run tests
        run: docker-compose -f docker-compose.ci.yml exec -T api pytest
      
      - name: Stop services
        run: docker-compose -f docker-compose.ci.yml down
```

## Production Deployment

### AWS ECS Deployment

```bash
# 1. Build and tag image
docker build -t phishing-api:latest -f Dockerfile.prod .

# 2. Tag for ECR
docker tag phishing-api:latest 123456789.dkr.ecr.us-east-1.amazonaws.com/phishing-api:latest

# 3. Push to ECR
docker push 123456789.dkr.ecr.us-east-1.amazonaws.com/phishing-api:latest

# 4. Update ECS service
aws ecs update-service --cluster phishing-cluster --service phishing-api --force-new-deployment
```

### Kubernetes Deployment

See `kubernetes/` directory for manifests.

## Security Best Practices

1. **Never commit secrets** - Use environment variables or secrets management
2. **Regular updates** - Keep base images and dependencies updated
3. **Scan images** - Use tools like Trivy or Snyk
4. **Minimal privileges** - Run as non-root user
5. **Network isolation** - Use Docker networks
6. **Resource limits** - Set CPU and memory limits
7. **Read-only filesystem** - Where possible
8. **Security scanning** - Regular vulnerability assessments

## Performance Tuning

### API Service

```yaml
environment:
  - WORKERS=8  # Number of Uvicorn workers
  - THREADS=4  # Threads per worker
```

### MongoDB

```bash
# Enable profiling
db.setProfilingLevel(1, { slowms: 100 })

# Check slow queries
db.system.profile.find().sort({ts: -1}).limit(10)
```

### Redis

```bash
# Monitor commands
redis-cli monitor

# Check slow log
redis-cli slowlog get 10

# Memory usage
redis-cli info memory
```

## Maintenance

### Regular Tasks

```bash
# Update images
docker-compose pull

# Rebuild with latest changes
docker-compose build --pull

# Clean up
docker system prune -a

# Backup databases
./scripts/backup.sh

# Rotate logs
docker-compose logs --no-log-prefix > logs/archive-$(date +%Y%m%d).log
```

### Updates

```bash
# Update single service
docker-compose up -d --no-deps --build api

# Rolling update (production)
docker-compose -f docker-compose.prod.yml up -d --no-deps --scale api=2 api
docker-compose -f docker-compose.prod.yml up -d --no-deps --scale api=1 api
```

## Support

For issues or questions:
- Check logs: `docker-compose logs`
- Review health checks: `docker-compose ps`
- Inspect containers: `docker inspect <container>`
- Check documentation: `docs/`

## Additional Resources

- [Docker Documentation](https://docs.docker.com/)
- [Docker Compose Documentation](https://docs.docker.com/compose/)
- [FastAPI Docker Guide](https://fastapi.tiangolo.com/deployment/docker/)
- [MongoDB Docker Guide](https://hub.docker.com/_/mongo)
- [Redis Docker Guide](https://hub.docker.com/_/redis)

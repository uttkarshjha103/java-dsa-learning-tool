# Docker Setup Validation Checklist

Use this checklist to validate the Docker setup before deployment.

## Pre-Deployment Validation

### 1. File Structure ✓

- [ ] `Dockerfile` exists and is updated
- [ ] `Dockerfile.prod` exists
- [ ] `docker-compose.yml` exists and is updated
- [ ] `docker-compose.prod.yml` exists
- [ ] `.dockerignore` exists
- [ ] `Makefile` exists
- [ ] All scripts in `scripts/` directory exist

### 2. Configuration Files ✓

- [ ] `scripts/mongo-init.js` exists
- [ ] `scripts/redis.conf` exists
- [ ] `scripts/redis-prod.conf` exists
- [ ] `.env.example` exists
- [ ] `.env.production` template exists

### 3. Documentation ✓

- [ ] `DOCKER_SETUP.md` exists
- [ ] `DOCKER_QUICK_START.md` exists
- [ ] `DOCKER_DEPLOYMENT_SUMMARY.md` exists
- [ ] `docker/README.md` exists

### 4. Extension Files ✓

- [ ] `phishing-detection-extension/Dockerfile` exists
- [ ] `phishing-detection-extension/Dockerfile.build` exists
- [ ] `phishing-detection-extension/nginx.conf` exists
- [ ] `phishing-detection-extension/.dockerignore` exists

## Build Validation

### 5. Development Build

```bash
# Build development images
docker-compose build

# Expected: All images build successfully
# Check for errors in output
```

- [ ] API image builds without errors
- [ ] No security warnings
- [ ] Build completes in reasonable time (<10 minutes)

### 6. Production Build

```bash
# Build production images
docker-compose -f docker-compose.prod.yml build

# Expected: All images build successfully
```

- [ ] Production API image builds without errors
- [ ] Image size is optimized (~600MB)
- [ ] Multi-stage build works correctly

### 7. Image Inspection

```bash
# Inspect API image
docker images | grep phishing

# Check image details
docker inspect phishing-detection-system_api
```

- [ ] Image size is reasonable
- [ ] Correct base image (python:3.11-slim)
- [ ] Non-root user configured
- [ ] Health check configured

## Runtime Validation

### 8. Start Services

```bash
# Start development environment
docker-compose up -d

# Check status
docker-compose ps
```

- [ ] All services start successfully
- [ ] No error messages in logs
- [ ] Services reach healthy state

### 9. Health Checks

```bash
# API health check
curl http://localhost:8000/api/v1/health

# MongoDB check
docker-compose exec mongodb mongosh --eval "db.adminCommand('ping')"

# Redis check
docker-compose exec redis redis-cli ping
```

- [ ] API returns healthy status
- [ ] MongoDB responds to ping
- [ ] Redis responds to ping

### 10. Service Communication

```bash
# Test API can connect to MongoDB
docker-compose logs api | grep -i mongodb

# Test API can connect to Redis
docker-compose logs api | grep -i redis
```

- [ ] No connection errors in logs
- [ ] Services communicate successfully
- [ ] Network isolation works

### 11. Volume Persistence

```bash
# Check volumes
docker volume ls | grep phishing

# Inspect volume
docker volume inspect phishing-detection-system_mongodb_data
```

- [ ] All volumes created
- [ ] Volumes have correct permissions
- [ ] Data persists after restart

### 12. Logging

```bash
# View logs
docker-compose logs api

# Check log format
docker-compose logs --tail=10 api
```

- [ ] Logs are readable
- [ ] Log format is correct (JSON in production)
- [ ] No excessive error messages

## Functionality Validation

### 13. API Endpoints

```bash
# Test health endpoint
curl http://localhost:8000/api/v1/health

# Test API docs
curl http://localhost:8000/docs

# Test analyze endpoint (if auth not required)
curl -X POST http://localhost:8000/api/v1/analyze/url \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com"}'
```

- [ ] Health endpoint responds
- [ ] API documentation accessible
- [ ] Endpoints respond correctly

### 14. Database Operations

```bash
# Connect to MongoDB
docker-compose exec mongodb mongosh -u admin -p password

# Check collections
use phishing_detection
show collections
```

- [ ] Can connect to MongoDB
- [ ] Collections are created
- [ ] Indexes are set up

### 15. Cache Operations

```bash
# Connect to Redis
docker-compose exec redis redis-cli

# Test cache
SET test "value"
GET test
```

- [ ] Can connect to Redis
- [ ] Can set/get values
- [ ] Persistence works

## Performance Validation

### 16. Resource Usage

```bash
# Check resource usage
docker stats --no-stream
```

- [ ] CPU usage is reasonable (<50% idle)
- [ ] Memory usage is within limits
- [ ] No memory leaks observed

### 17. Response Times

```bash
# Test API response time
time curl http://localhost:8000/api/v1/health
```

- [ ] Health check responds in <100ms
- [ ] API endpoints respond quickly
- [ ] No timeout errors

### 18. Concurrent Requests

```bash
# Test with multiple requests
for i in {1..10}; do
  curl http://localhost:8000/api/v1/health &
done
wait
```

- [ ] Handles concurrent requests
- [ ] No errors under load
- [ ] Response times remain stable

## Security Validation

### 19. User Permissions

```bash
# Check container user
docker-compose exec api whoami

# Check file permissions
docker-compose exec api ls -la /app
```

- [ ] Container runs as non-root user
- [ ] File permissions are correct
- [ ] No unnecessary privileges

### 20. Network Isolation

```bash
# Check network
docker network inspect phishing-detection-system_phishing-network
```

- [ ] Services are on isolated network
- [ ] External access is controlled
- [ ] No unnecessary port exposure

### 21. Secrets Management

```bash
# Check for secrets in images
docker history phishing-detection-system_api | grep -i password
```

- [ ] No secrets in image layers
- [ ] Environment variables used correctly
- [ ] No hardcoded credentials

## Backup and Restore Validation

### 22. Backup Process

```bash
# Run backup
./scripts/backup.sh

# Check backup files
ls -lh backups/
```

- [ ] Backup script runs successfully
- [ ] Backup files are created
- [ ] Backup size is reasonable

### 23. Restore Process

```bash
# Test restore (on test data)
./scripts/restore.sh backups/latest-backup.tar.gz
```

- [ ] Restore script runs successfully
- [ ] Data is restored correctly
- [ ] Services work after restore

## Automation Validation

### 24. Makefile Commands

```bash
# Test common commands
make help
make ps
make logs
make health
```

- [ ] All Makefile commands work
- [ ] No syntax errors
- [ ] Commands produce expected output

### 25. Scripts Execution

```bash
# Test build script
./scripts/build-and-push.sh

# Test backup script
./scripts/backup.sh
```

- [ ] Scripts are executable
- [ ] Scripts run without errors
- [ ] Scripts produce expected results

## Production Readiness

### 26. Environment Configuration

```bash
# Check production environment
cat .env.production
```

- [ ] All required variables defined
- [ ] No default passwords
- [ ] Secure configuration

### 27. Resource Limits

```bash
# Check resource limits
docker-compose -f docker-compose.prod.yml config | grep -A 5 resources
```

- [ ] CPU limits configured
- [ ] Memory limits configured
- [ ] Limits are appropriate

### 28. Monitoring Setup

```bash
# Check health check configuration
docker-compose -f docker-compose.prod.yml config | grep -A 5 healthcheck
```

- [ ] Health checks configured
- [ ] Intervals are appropriate
- [ ] Timeouts are reasonable

## Documentation Validation

### 29. Documentation Completeness

- [ ] Quick start guide is clear
- [ ] Setup guide is comprehensive
- [ ] Troubleshooting section is helpful
- [ ] Examples are accurate

### 30. Code Comments

```bash
# Check Dockerfile comments
cat Dockerfile | grep "#"
```

- [ ] Dockerfiles are well-commented
- [ ] Scripts have usage instructions
- [ ] Configuration files are documented

## Final Checks

### 31. Clean Shutdown

```bash
# Stop services
docker-compose down

# Check cleanup
docker-compose ps
```

- [ ] Services stop gracefully
- [ ] No orphaned containers
- [ ] Volumes persist (if intended)

### 32. Clean Restart

```bash
# Restart services
docker-compose up -d

# Verify functionality
curl http://localhost:8000/api/v1/health
```

- [ ] Services restart successfully
- [ ] Data persists across restarts
- [ ] No errors after restart

### 33. Production Deployment Test

```bash
# Test production configuration
docker-compose -f docker-compose.prod.yml up -d

# Verify production settings
docker-compose -f docker-compose.prod.yml ps
```

- [ ] Production services start
- [ ] Production configuration works
- [ ] Resource limits are enforced

## Sign-Off

### Validation Summary

- Total Checks: 33
- Passed: ___
- Failed: ___
- Skipped: ___

### Issues Found

1. _____________________
2. _____________________
3. _____________________

### Recommendations

1. _____________________
2. _____________________
3. _____________________

### Approval

- [ ] Development environment validated
- [ ] Production environment validated
- [ ] Documentation reviewed
- [ ] Security checks passed
- [ ] Performance acceptable
- [ ] Ready for deployment

**Validated By**: _____________________
**Date**: _____________________
**Signature**: _____________________

## Quick Validation Script

Save this as `validate-docker.sh`:

```bash
#!/bin/bash

echo "Running Docker validation..."

# Build
echo "1. Building images..."
docker-compose build || exit 1

# Start
echo "2. Starting services..."
docker-compose up -d || exit 1

# Wait for services
echo "3. Waiting for services to be healthy..."
sleep 10

# Health checks
echo "4. Checking API health..."
curl -f http://localhost:8000/api/v1/health || exit 1

echo "5. Checking MongoDB..."
docker-compose exec -T mongodb mongosh --quiet --eval "db.adminCommand('ping')" || exit 1

echo "6. Checking Redis..."
docker-compose exec -T redis redis-cli ping || exit 1

# Resource check
echo "7. Checking resource usage..."
docker stats --no-stream

# Cleanup
echo "8. Stopping services..."
docker-compose down

echo "✓ All validation checks passed!"
```

Run with: `chmod +x validate-docker.sh && ./validate-docker.sh`

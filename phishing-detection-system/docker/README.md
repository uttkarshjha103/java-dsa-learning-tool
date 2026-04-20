# Docker Configuration

This directory contains Docker-related configuration files for the Phishing Detection System.

## Directory Structure

```
docker/
├── README.md                 # This file
├── Dockerfile               # Development Dockerfile
├── Dockerfile.prod          # Production-optimized Dockerfile
├── docker-compose.yml       # Development compose file
├── docker-compose.prod.yml  # Production compose file
├── docker-compose.ci.yml    # CI/CD compose file
├── .dockerignore           # Files to exclude from build
└── scripts/
    ├── mongo-init.js       # MongoDB initialization
    ├── redis.conf          # Redis development config
    ├── redis-prod.conf     # Redis production config
    ├── build-and-push.sh   # Build and push images
    ├── backup.sh           # Database backup script
    └── restore.sh          # Database restore script
```

## Available Images

### 1. API Service (FastAPI Backend)

**Development Image**: `Dockerfile`
- Base: `python:3.11-slim`
- Size: ~800MB
- Features: All development tools, hot reload
- Use: Local development and testing

**Production Image**: `Dockerfile.prod`
- Base: `python:3.11-slim`
- Size: ~600MB
- Features: Optimized, security hardened, multi-stage build
- Use: Production deployment

### 2. MongoDB

**Image**: `mongo:7.0`
- Official MongoDB image
- Includes initialization script
- Configured with authentication

### 3. Redis

**Image**: `redis:7-alpine`
- Official Redis Alpine image
- Custom configuration files
- AOF persistence enabled

### 4. Browser Extension Builder

**Image**: Custom Node.js build
- Builds extension from source
- Outputs to volume for extraction

## Image Optimization

### Multi-Stage Builds

Both Dockerfiles use multi-stage builds:

```dockerfile
# Stage 1: Builder
FROM python:3.11-slim as builder
# Install build dependencies
# Install Python packages

# Stage 2: Runtime
FROM python:3.11-slim
# Copy only runtime dependencies
# Minimal runtime environment
```

**Benefits**:
- 40-50% smaller final image
- Faster builds with layer caching
- Improved security (no build tools in production)

### Size Comparison

| Image | Development | Production | Savings |
|-------|-------------|------------|---------|
| API   | ~800MB      | ~600MB     | 25%     |

## Security Features

### 1. Non-Root User

All containers run as non-root user:

```dockerfile
RUN useradd -m -u 1000 appuser
USER appuser
```

### 2. Minimal Base Images

- Using `slim` variants where possible
- Alpine images for Redis
- Only essential runtime dependencies

### 3. No Secrets in Images

- All secrets via environment variables
- `.dockerignore` excludes sensitive files
- Secrets management via Docker secrets or env vars

### 4. Security Scanning

```bash
# Scan images for vulnerabilities
docker scan phishing-api:latest

# Or use Trivy
trivy image phishing-api:latest
```

## Build Process

### Development Build

```bash
# Build all services
docker-compose build

# Build specific service
docker-compose build api

# Build with no cache
docker-compose build --no-cache
```

### Production Build

```bash
# Build production images
docker-compose -f docker-compose.prod.yml build

# Build and tag
docker build -t phishing-api:v1.0.0 -f Dockerfile.prod .

# Multi-platform build
docker buildx build --platform linux/amd64,linux/arm64 \
  -t phishing-api:latest -f Dockerfile.prod .
```

## Configuration

### Environment Variables

Required variables in `.env`:

```bash
# Application
ENVIRONMENT=production
DEBUG=false
SECRET_KEY=your-secret-key

# Database
MONGODB_URL=mongodb://admin:password@mongodb:27017
MONGODB_PASSWORD=secure-password

# Cache
REDIS_URL=redis://:password@redis:6379/0
REDIS_PASSWORD=secure-password

# API Keys
GEMINI_API_KEY=your-key
MISP_API_KEY=your-key
OTX_API_KEY=your-key
```

### Resource Limits

Production compose file includes resource limits:

```yaml
deploy:
  resources:
    limits:
      cpus: '2'
      memory: 4G
    reservations:
      cpus: '1'
      memory: 2G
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

### Service Discovery

Services communicate using service names:
- `mongodb:27017` - MongoDB
- `redis:6379` - Redis
- `api:8000` - API service

## Volumes

### Persistent Data

```yaml
volumes:
  mongodb_data:      # Database files
  mongodb_config:    # MongoDB config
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
  -v $(pwd):/backup alpine tar czf /backup/backup.tar.gz /data

# Remove unused volumes
docker volume prune
```

## Health Checks

All services include health checks:

```yaml
healthcheck:
  test: ["CMD", "curl", "-f", "http://localhost:8000/api/v1/health"]
  interval: 30s
  timeout: 10s
  retries: 3
  start_period: 10s
```

## Logging

### Log Drivers

Production uses JSON file logging with rotation:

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

# Export logs
docker-compose logs --no-log-prefix > logs.txt
```

## Monitoring

### Container Stats

```bash
# Real-time stats
docker stats

# Specific container
docker stats phishing-api

# Export stats
docker stats --no-stream > stats.txt
```

### Health Status

```bash
# Check all services
docker-compose ps

# Check specific service
docker-compose ps api

# Health check
curl http://localhost:8000/api/v1/health
```

## Backup and Restore

### Automated Backup

```bash
# Run backup script
./scripts/backup.sh

# Backup to specific directory
./scripts/backup.sh /path/to/backups

# Using Makefile
make backup
```

### Restore

```bash
# List available backups
ls -lh backups/

# Restore from backup
./scripts/restore.sh backups/phishing-detection-backup-20240101-120000.tar.gz

# Using Makefile
make restore
```

## CI/CD Integration

### GitHub Actions

```yaml
- name: Build Docker images
  run: docker-compose -f docker-compose.ci.yml build

- name: Run tests
  run: docker-compose -f docker-compose.ci.yml run --rm api pytest
```

### GitLab CI

```yaml
build:
  script:
    - docker-compose -f docker-compose.ci.yml build
    - docker-compose -f docker-compose.ci.yml run --rm api pytest
```

## Deployment

### Docker Swarm

```bash
# Initialize swarm
docker swarm init

# Deploy stack
docker stack deploy -c docker-compose.prod.yml phishing

# Check services
docker stack services phishing
```

### Kubernetes

See `kubernetes/` directory for manifests.

### AWS ECS

```bash
# Build and tag
docker build -t phishing-api:latest -f Dockerfile.prod .

# Tag for ECR
docker tag phishing-api:latest 123456789.dkr.ecr.us-east-1.amazonaws.com/phishing-api:latest

# Push to ECR
docker push 123456789.dkr.ecr.us-east-1.amazonaws.com/phishing-api:latest
```

## Troubleshooting

### Common Issues

1. **Port conflicts**
   ```bash
   # Change port in docker-compose.yml
   ports:
     - "8001:8000"
   ```

2. **Out of memory**
   ```bash
   # Increase Docker memory limit
   # Docker Desktop: Settings > Resources > Memory
   ```

3. **Build failures**
   ```bash
   # Clean build cache
   docker builder prune -a
   
   # Build with no cache
   docker-compose build --no-cache
   ```

4. **Network issues**
   ```bash
   # Recreate network
   docker-compose down
   docker network prune
   docker-compose up -d
   ```

## Best Practices

1. **Use .dockerignore** - Exclude unnecessary files
2. **Multi-stage builds** - Reduce image size
3. **Layer caching** - Order commands for better caching
4. **Health checks** - Always include health checks
5. **Resource limits** - Set appropriate limits
6. **Security scanning** - Regular vulnerability scans
7. **Logging** - Structured logging with rotation
8. **Backups** - Regular automated backups
9. **Monitoring** - Track resource usage
10. **Documentation** - Keep docs up to date

## Additional Resources

- [Docker Documentation](https://docs.docker.com/)
- [Docker Compose Documentation](https://docs.docker.com/compose/)
- [Docker Best Practices](https://docs.docker.com/develop/dev-best-practices/)
- [Dockerfile Best Practices](https://docs.docker.com/develop/develop-images/dockerfile_best-practices/)

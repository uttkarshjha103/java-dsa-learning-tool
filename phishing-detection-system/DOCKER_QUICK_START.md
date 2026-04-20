# Docker Quick Start Guide

## Prerequisites

- Docker Engine 20.10+
- Docker Compose 2.0+
- 4GB RAM minimum (8GB recommended)
- 10GB free disk space

## Quick Start (5 minutes)

### 1. Clone and Setup

```bash
cd phishing-detection-system

# Copy environment file
cp .env.example .env

# Edit environment variables (add your API keys)
nano .env
```

### 2. Start Services

```bash
# Using Docker Compose
docker-compose up -d

# OR using Makefile
make up
```

### 3. Verify Services

```bash
# Check service status
docker-compose ps

# Check health
curl http://localhost:8000/api/v1/health

# View logs
docker-compose logs -f api
```

### 4. Test API

```bash
# Health check
curl http://localhost:8000/api/v1/health

# Analyze URL (example)
curl -X POST http://localhost:8000/api/v1/analyze/url \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com"}'
```

## Common Commands

```bash
# Start services
make up

# Stop services
make down

# View logs
make logs

# Restart services
make restart

# Run tests
make test

# Open shell
make shell

# Backup databases
make backup

# Clean up
make clean
```

## Service URLs

- **API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **MongoDB**: localhost:27017
- **Redis**: localhost:6379

## Default Credentials

### MongoDB
- Username: `admin`
- Password: `password` (change in production!)

### Redis
- No password in development
- Set password in production via `REDIS_PASSWORD`

## Troubleshooting

### Services won't start

```bash
# Check logs
docker-compose logs

# Check Docker resources
docker system df

# Clean up and retry
make clean
make up
```

### Port conflicts

```bash
# Check what's using the port
lsof -i :8000

# Change port in docker-compose.yml
ports:
  - "8001:8000"
```

### Database connection issues

```bash
# Check MongoDB is running
docker-compose ps mongodb

# Check MongoDB logs
docker-compose logs mongodb

# Restart MongoDB
docker-compose restart mongodb
```

## Production Deployment

```bash
# Set environment variables
export MONGODB_PASSWORD="secure-password"
export REDIS_PASSWORD="secure-password"
export SECRET_KEY="your-secret-key"
export GEMINI_API_KEY="your-api-key"

# Build production images
make build-prod

# Start production services
make up-prod

# Check status
make ps-prod
```

## Next Steps

1. Read [DOCKER_SETUP.md](DOCKER_SETUP.md) for detailed documentation
2. Configure API keys in `.env`
3. Review security settings for production
4. Set up monitoring and alerting
5. Configure backups

## Support

- Documentation: `docs/`
- Logs: `docker-compose logs`
- Health: `curl http://localhost:8000/api/v1/health`

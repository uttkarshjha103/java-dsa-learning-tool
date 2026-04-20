# Phishing Detection System - Startup Guide

## Current Status

✅ **FastAPI Backend:** Running on http://localhost:8000  
⚠️ **MongoDB:** Requires manual setup  
⚠️ **Redis:** Requires manual setup  

---

## Quick Start (Without Docker)

### Prerequisites
- Python 3.9+
- MongoDB (local or cloud)
- Redis (local or cloud)
- pip

### Step 1: Install Dependencies

```bash
cd phishing-detection-system
pip install -r requirements.txt
```

### Step 2: Setup Environment Variables

```bash
cp .env.example .env
```

Edit `.env` with your configuration:
```env
# MongoDB
MONGODB_URL=mongodb://localhost:27017
MONGODB_DB_NAME=phishing_detection

# Redis
REDIS_URL=redis://localhost:6379

# API Configuration
HOST=0.0.0.0
PORT=8000
WORKERS=4

# Security
SECRET_KEY=your-secret-key-change-in-production
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# CORS
CORS_ORIGINS=["http://localhost:3000", "http://localhost:8000"]
```

### Step 3: Start MongoDB

**Option A: Local MongoDB**
```bash
# Windows
mongod

# macOS
brew services start mongodb-community

# Linux
sudo systemctl start mongod
```

**Option B: MongoDB Atlas (Cloud)**
1. Create account at https://www.mongodb.com/cloud/atlas
2. Create a cluster
3. Get connection string
4. Update `MONGODB_URL` in `.env`

### Step 4: Start Redis

**Option A: Local Redis**
```bash
# Windows (using WSL or Redis for Windows)
redis-server

# macOS
brew services start redis

# Linux
sudo systemctl start redis-server
```

**Option B: Redis Cloud**
1. Create account at https://redis.com/try-free/
2. Create a database
3. Get connection string
4. Update `REDIS_URL` in `.env`

### Step 5: Initialize Database

```bash
python scripts/init_db.py
```

This will:
- Create all collections
- Create all indexes
- Initialize schema

### Step 6: Start FastAPI Server

```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Or use the provided startup script:
```bash
python app/main.py
```

---

## Access the Application

### API Documentation
- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

### Health Check
```bash
curl http://localhost:8000/api/v1/health
```

### Root Endpoint
```bash
curl http://localhost:8000/
```

---

## Docker Setup (Alternative)

If Docker is available on your system:

```bash
# Start services
docker compose up -d

# Initialize database
docker compose exec api python scripts/init_db.py

# View logs
docker compose logs -f api
```

---

## Testing the API

### 1. Register a User

```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "full_name": "John Doe",
    "password": "secure_password",
    "role": "user"
  }'
```

### 2. Login

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "secure_password"
  }'
```

Response:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "user": {
    "_id": "user_id",
    "email": "user@example.com",
    "full_name": "John Doe",
    "role": "user",
    "created_at": "2026-04-11T...",
    "updated_at": "2026-04-11T...",
    "is_active": true,
    "last_login": "2026-04-11T..."
  }
}
```

### 3. Get Current User

```bash
curl -X GET http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer <access_token>"
```

### 4. Create API Key

```bash
curl -X POST http://localhost:8000/api/v1/auth/api-key \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "My Integration",
    "expires_in_days": 90
  }'
```

### 5. Use API Key

```bash
curl -X GET http://localhost:8000/api/v1/health \
  -H "X-API-Key: <api_key>"
```

---

## Troubleshooting

### MongoDB Connection Error
```
Error: MongoDB not connected
```
**Solution:**
- Verify MongoDB is running
- Check `MONGODB_URL` in `.env`
- Ensure MongoDB is accessible on the network

### Redis Connection Error
```
Error: Redis not connected
```
**Solution:**
- Verify Redis is running
- Check `REDIS_URL` in `.env`
- Ensure Redis is accessible on the network

### Port Already in Use
```
Address already in use
```
**Solution:**
```bash
# Change port in .env or command line
python -m uvicorn app.main:app --port 8001
```

### Import Errors
```
ImportError: cannot import name 'X' from 'Y'
```
**Solution:**
```bash
# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

---

## Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_auth.py -v

# Run with coverage
pytest tests/ --cov=app --cov-report=html
```

---

## Development Workflow

### 1. Make Changes
Edit files in `app/` directory

### 2. Auto-reload
FastAPI with `--reload` flag automatically reloads on file changes

### 3. Check Logs
Monitor the terminal for errors and logs

### 4. Test Changes
Use Swagger UI at http://localhost:8000/docs

### 5. Run Tests
```bash
pytest tests/ -v
```

---

## Production Deployment

### Using Gunicorn

```bash
pip install gunicorn

gunicorn app.main:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000
```

### Using Docker

```bash
docker build -t phishing-detection:latest .
docker run -p 8000:8000 phishing-detection:latest
```

### Environment Variables for Production

```env
# Security
SECRET_KEY=<generate-strong-random-key>
DEBUG=false

# Database
MONGODB_URL=<production-mongodb-url>
MONGODB_DB_NAME=phishing_detection_prod

# Redis
REDIS_URL=<production-redis-url>

# API
HOST=0.0.0.0
PORT=8000
WORKERS=4
LOG_LEVEL=info

# CORS
CORS_ORIGINS=["https://yourdomain.com"]
CORS_ALLOW_CREDENTIALS=true
```

---

## Monitoring

### Health Check Endpoint
```bash
curl http://localhost:8000/api/v1/health
```

### Readiness Check
```bash
curl http://localhost:8000/api/v1/health/ready
```

### Logs
```bash
# View application logs
tail -f logs/app.log

# View with filtering
grep ERROR logs/app.log
```

---

## Next Steps

1. ✅ Start the API server
2. ✅ Test authentication endpoints
3. ⏳ Implement Phase 2 (Detection Engines)
4. ⏳ Add Gemini API integration
5. ⏳ Build browser extension
6. ⏳ Deploy to production

---

## Support

For issues or questions:
1. Check documentation in `/docs` folder
2. Review API docs at http://localhost:8000/docs
3. Check logs for error messages
4. Refer to README.md for general information

---

**Status:** Ready for Phase 2 Implementation

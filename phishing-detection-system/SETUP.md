# Setup Guide: Phishing Detection System

## Project Overview

This is a FastAPI-based backend for the Real-Time AI/ML-Based Phishing Detection and Prevention System. The project is containerized with Docker and uses MongoDB for data storage and Redis for caching.

## Project Structure

```
phishing-detection-system/
├── app/                          # Main application package
│   ├── api/                      # API routes
│   │   └── v1/
│   │       ├── endpoints/        # API endpoint handlers
│   │       │   ├── analysis.py   # URL/Email/SMS analysis endpoints
│   │       │   ├── reputation.py # Domain reputation endpoints
│   │       │   ├── feedback.py   # User feedback endpoints
│   │       │   └── health.py     # Health check endpoints
│   │       └── api.py            # API router aggregator
│   ├── core/                     # Core utilities
│   │   ├── config.py             # Database and service connections
│   │   ├── security.py           # Authentication and password hashing
│   │   ├── exceptions.py         # Custom exception classes
│   │   └── logging.py            # Logging configuration
│   ├── models/                   # Pydantic data models
│   │   ├── detection.py          # Detection result models
│   │   ├── email.py              # Email data models
│   │   └── feedback.py           # Feedback models
│   ├── services/                 # Business logic services
│   │   ├── detection_engine.py   # Main detection orchestrator
│   │   ├── url_analyzer.py       # URL analysis service
│   │   └── cache_service.py      # Cache operations
│   └── main.py                   # FastAPI application entry point
├── tests/                        # Test suite
│   ├── test_api.py              # API endpoint tests
│   └── test_services.py         # Service layer tests (placeholder)
├── Dockerfile                    # Docker image definition
├── docker-compose.yml            # Docker Compose configuration
├── requirements.txt              # Python dependencies
├── config.py                     # Application settings
├── .env.example                  # Environment variables template
├── pytest.ini                    # Pytest configuration
├── .gitignore                    # Git ignore rules
├── README.md                     # Project documentation
└── SETUP.md                      # This file
```

## Prerequisites

- Python 3.9 or higher
- Docker and Docker Compose (for containerized setup)
- Git

## Installation

### Option 1: Docker Compose (Recommended for Development)

1. **Clone the repository:**
   ```bash
   cd phishing-detection-system
   ```

2. **Create environment file:**
   ```bash
   cp .env.example .env
   ```

3. **Start all services:**
   ```bash
   docker-compose up -d
   ```

4. **Verify services are running:**
   ```bash
   docker-compose ps
   ```

5. **Access the API:**
   - API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs
   - ReDoc: http://localhost:8000/redoc

6. **View logs:**
   ```bash
   docker-compose logs -f api
   ```

7. **Stop services:**
   ```bash
   docker-compose down
   ```

### Option 2: Manual Setup (Local Development)

1. **Create virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Create environment file:**
   ```bash
   cp .env.example .env
   ```

4. **Configure MongoDB and Redis:**
   - Ensure MongoDB is running on localhost:27017
   - Ensure Redis is running on localhost:6379
   - Or update .env with your connection strings

5. **Run the application:**
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

6. **Access the API:**
   - API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs

## Configuration

### Environment Variables

Edit `.env` file to configure:

```env
# Application
ENVIRONMENT=development          # development or production
DEBUG=true                       # Enable debug mode
LOG_LEVEL=INFO                   # DEBUG, INFO, WARNING, ERROR

# Server
HOST=0.0.0.0                     # Server host
PORT=8000                        # Server port
WORKERS=4                        # Number of workers

# Database
MONGODB_URL=mongodb://mongodb:27017  # MongoDB connection
MONGODB_DB_NAME=phishing_detection   # Database name

# Cache
REDIS_URL=redis://redis:6379/0  # Redis connection

# Security
SECRET_KEY=your-secret-key       # JWT secret key
ALGORITHM=HS256                  # JWT algorithm

# API Keys (for external services)
GEMINI_API_KEY=your-key          # Google Gemini API key
MISP_URL=https://misp.example.com
MISP_API_KEY=your-key
OTX_API_KEY=your-key

# Rate Limiting
RATE_LIMIT_REQUESTS=100          # Requests per period
RATE_LIMIT_PERIOD=60             # Period in seconds

# Analysis Timeouts
URL_ANALYSIS_TIMEOUT_MS=100      # URL analysis timeout
EMAIL_ANALYSIS_TIMEOUT_MS=500    # Email analysis timeout
VISUAL_ANALYSIS_TIMEOUT_MS=30000 # Visual analysis timeout
CACHE_TTL_HOURS=24               # Cache time-to-live

# Logging
LOG_FORMAT=json                  # json or text
LOG_FILE=logs/app.log            # Log file path

# CORS
CORS_ORIGINS=["http://localhost:3000"]  # Allowed origins
```

## Running Tests

### Run all tests:
```bash
pytest tests/ -v
```

### Run specific test file:
```bash
pytest tests/test_api.py -v
```

### Run with coverage:
```bash
pytest tests/ --cov=app --cov-report=html
```

### Run tests in Docker:
```bash
docker-compose exec api pytest tests/ -v
```

## Code Quality

### Format code with Black:
```bash
black app/
```

### Lint with Flake8:
```bash
flake8 app/
```

### Type checking with mypy:
```bash
mypy app/
```

### Run all checks:
```bash
black app/ && flake8 app/ && mypy app/
```

## Building Docker Image

### Build image:
```bash
docker build -t phishing-detection:latest .
```

### Run container:
```bash
docker run -p 8000:8000 \
  -e MONGODB_URL=mongodb://host.docker.internal:27017 \
  -e REDIS_URL=redis://host.docker.internal:6379/0 \
  phishing-detection:latest
```

## API Endpoints

### Health Check
- `GET /api/v1/health` - Health status
- `GET /api/v1/health/ready` - Readiness status

### Analysis (Placeholder - to be implemented)
- `POST /api/v1/analyze/url` - Analyze URL
- `POST /api/v1/analyze/email` - Analyze email
- `POST /api/v1/analyze/sms` - Analyze SMS

### Reputation (Placeholder - to be implemented)
- `GET /api/v1/reputation/{domain}` - Get domain reputation

### Feedback (Placeholder - to be implemented)
- `POST /api/v1/feedback` - Submit feedback
- `POST /api/v1/report` - Submit report

## Database Schema

### Collections (to be created in Phase 2)

- `url_analyses` - URL analysis results
- `email_analyses` - Email analysis results
- `domain_reputation` - Domain reputation scores
- `user_feedback` - User feedback data
- `threat_indicators` - Threat intelligence indicators
- `phishing_campaigns` - Detected phishing campaigns

## Monitoring

### Logs
- Structured JSON logging to stdout
- Log file: `logs/app.log`
- Log level configurable via `LOG_LEVEL` env var

### Health Checks
- Liveness probe: `GET /api/v1/health`
- Readiness probe: `GET /api/v1/health/ready`

### Metrics (to be implemented)
- Prometheus metrics endpoint: `/metrics`
- Response time tracking
- Error rate tracking
- Cache hit rate tracking

## Troubleshooting

### MongoDB Connection Error
```
Error: Failed to connect to MongoDB
```
**Solution:**
- Ensure MongoDB is running: `docker-compose ps mongodb`
- Check connection string in `.env`
- Verify MongoDB is accessible on the configured port

### Redis Connection Error
```
Error: Failed to connect to Redis
```
**Solution:**
- Ensure Redis is running: `docker-compose ps redis`
- Check connection string in `.env`
- Verify Redis is accessible on the configured port

### Port Already in Use
```
Error: Address already in use
```
**Solution:**
- Change port in `.env` or docker-compose.yml
- Or kill process using the port:
  ```bash
  # On Linux/Mac
  lsof -i :8000
  kill -9 <PID>
  
  # On Windows
  netstat -ano | findstr :8000
  taskkill /PID <PID> /F
  ```

### Import Errors
```
ModuleNotFoundError: No module named 'app'
```
**Solution:**
- Ensure you're in the project root directory
- Activate virtual environment: `source venv/bin/activate`
- Reinstall dependencies: `pip install -r requirements.txt`

## Development Workflow

1. **Create feature branch:**
   ```bash
   git checkout -b feature/your-feature
   ```

2. **Make changes and test:**
   ```bash
   pytest tests/ -v
   ```

3. **Format and lint:**
   ```bash
   black app/ && flake8 app/
   ```

4. **Commit changes:**
   ```bash
   git add .
   git commit -m "Add your feature"
   ```

5. **Push and create pull request:**
   ```bash
   git push origin feature/your-feature
   ```

## Next Steps

1. **Phase 2**: Implement MongoDB schema and connection pooling
2. **Phase 2**: Implement Redis caching layer
3. **Phase 2**: Implement authentication and authorization
4. **Phase 2**: Implement rate limiting middleware
5. **Phase 2**: Implement logging and error handling
6. **Phase 3**: Implement detection engines (NLP, URL, Visual, Graph)
7. **Phase 4**: Integrate external APIs (Gemini, MISP, OTX)
8. **Phase 5**: Implement analysis endpoints
9. **Phase 6**: Add comprehensive tests
10. **Phase 7**: Deploy to production

## Support

For issues or questions:
1. Check the troubleshooting section above
2. Review logs: `docker-compose logs api`
3. Check API documentation: http://localhost:8000/docs
4. Open an issue on GitHub

## License

MIT License - See LICENSE file for details

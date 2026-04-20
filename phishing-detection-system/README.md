# Real-Time AI/ML-Based Phishing Detection System

A comprehensive, multi-layer phishing detection and prevention system using advanced AI/ML techniques, real-time analysis, and threat intelligence integration.

## Features

- **Real-Time URL Analysis**: Multi-factor URL validation with <100ms response time
- **Email Phishing Detection**: NLP-based classification using Google Gemini API
- **SMS Phishing Detection**: Pattern-based SMS analysis
- **Domain Reputation**: Threat intelligence integration (MISP, AlienVault OTX)
- **Visual Detection**: Fake login page detection using CNN models
- **Graph-Based Campaign Detection**: Identify coordinated phishing campaigns
- **Browser Extension**: Chrome extension for real-time URL scanning
- **Email Plugin**: Gmail and Outlook integration
- **Continuous Learning**: User feedback-driven model improvement

## Quick Start

### Prerequisites

- Python 3.9+
- Docker & Docker Compose
- Git

### Local Development Setup

1. Clone the repository:
```bash
git clone <repo-url>
cd phishing-detection-system
```

2. Create environment file:
```bash
cp .env.example .env
# Edit .env with your API keys and configuration
```

3. Start services with Docker Compose:
```bash
docker-compose up -d
```

4. Access the API:
- API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Manual Setup (without Docker)

1. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure environment:
```bash
cp .env.example .env
# Edit .env with your configuration
```

4. Run the application:
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Project Structure

```
phishing-detection-system/
├── app/
│   ├── api/
│   │   ├── v1/
│   │   │   ├── endpoints/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── analysis.py
│   │   │   │   ├── reputation.py
│   │   │   │   ├── feedback.py
│   │   │   │   └── health.py
│   │   │   ├── __init__.py
│   │   │   └── api.py
│   │   └── __init__.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   ├── security.py
│   │   ├── exceptions.py
│   │   └── logging.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── detection.py
│   │   ├── email.py
│   │   └── feedback.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── detection_engine.py
│   │   ├── url_analyzer.py
│   │   ├── nlp_analyzer.py
│   │   └── cache_service.py
│   ├── __init__.py
│   └── main.py
├── tests/
│   ├── __init__.py
│   ├── test_api.py
│   └── test_services.py
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
├── config.py
└── README.md
```

## API Endpoints

### Analysis Endpoints

- `POST /api/v1/analyze/url` - Analyze URL for phishing
- `POST /api/v1/analyze/email` - Analyze email for phishing
- `POST /api/v1/analyze/sms` - Analyze SMS for phishing

### Reputation Endpoints

- `GET /api/v1/reputation/{domain}` - Get domain reputation

### Feedback Endpoints

- `POST /api/v1/feedback` - Submit user feedback
- `POST /api/v1/report` - Submit phishing report

### Health Endpoints

- `GET /api/v1/health` - Health check
- `GET /api/v1/metrics` - System metrics

## Configuration

See `.env.example` for all available configuration options:

- `ENVIRONMENT`: Development or production
- `DEBUG`: Enable debug mode
- `LOG_LEVEL`: Logging level (DEBUG, INFO, WARNING, ERROR)
- `MONGODB_URL`: MongoDB connection string
- `REDIS_URL`: Redis connection string
- `GEMINI_API_KEY`: Google Gemini API key
- `MISP_URL`: MISP server URL
- `MISP_API_KEY`: MISP API key
- `OTX_API_KEY`: AlienVault OTX API key

## Development

### Running Tests

```bash
pytest tests/ -v
```

### Code Quality

```bash
# Format code
black app/

# Lint code
flake8 app/

# Type checking
mypy app/
```

### Building Docker Image

```bash
docker build -t phishing-detection:latest .
```

## Deployment

### Docker Compose (Development)

```bash
docker-compose up -d
```

### Kubernetes (Production)

See `k8s/` directory for Kubernetes manifests.

```bash
kubectl apply -f k8s/
```

### AWS Deployment

See deployment guide for AWS ECS/EKS setup.

## Monitoring

- **Logs**: Structured JSON logging to stdout
- **Metrics**: Prometheus metrics at `/metrics`
- **Tracing**: OpenTelemetry integration (optional)

## Security

- All API endpoints require authentication
- Rate limiting: 100 requests/minute per user
- TLS 1.3 for all network communication
- Input validation and sanitization
- CSRF protection on state-changing endpoints

## Contributing

1. Create a feature branch
2. Make your changes
3. Write tests
4. Submit a pull request

## License

MIT License - See LICENSE file for details

## Support

For issues and questions, please open an issue on GitHub.

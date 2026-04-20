# CI Pipeline Quick Reference

## 🚀 Quick Commands

### Run All CI Tests Locally
```bash
# Linux/Mac
./scripts/run_ci_tests.sh

# Windows
.\scripts\run_ci_tests.ps1
```

### Start Test Services
```bash
docker-compose -f docker-compose.ci.yml up -d
```

### Stop Test Services
```bash
docker-compose -f docker-compose.ci.yml down
```

## 🧪 Individual Test Commands

### Linting
```bash
black --check .                    # Check formatting
black .                            # Fix formatting
isort --check-only .               # Check imports
isort .                            # Fix imports
flake8 app/ tests/                 # Lint code
mypy app/                          # Type check
```

### Unit Tests
```bash
pytest tests/ -m "not integration and not e2e"
pytest tests/ -v --cov=app --cov-report=html
```

### Integration Tests
```bash
pytest tests/test_api_integration.py -v
pytest tests/test_report_endpoint_integration.py -v
```

### Property-Based Tests
```bash
HYPOTHESIS_PROFILE=ci pytest tests/test_property_based_*.py -v
pytest tests/test_property_based_*.py --hypothesis-show-statistics
```

### E2E Tests
```bash
pytest tests/test_email_plugin_e2e.py -v
```

### Extension Tests
```bash
cd phishing-detection-extension
npm test
npm test -- --coverage
```

### Security Scans
```bash
safety check                       # Check dependencies
bandit -r app/                     # Scan code
```

## 📊 Coverage Commands

### Generate Coverage Report
```bash
pytest tests/ --cov=app --cov-report=html
open htmlcov/index.html           # Mac
xdg-open htmlcov/index.html       # Linux
start htmlcov/index.html          # Windows
```

### Coverage by Module
```bash
pytest tests/ --cov=app --cov-report=term-missing
```

### Coverage Threshold
```bash
pytest tests/ --cov=app --cov-fail-under=90
```

## 🔧 Environment Setup

### Required Environment Variables
```bash
export MONGODB_URL="mongodb://localhost:27017"
export REDIS_URL="redis://localhost:6379"
export GEMINI_API_KEY="your-api-key"
export MISP_URL="http://misp.local"
export MISP_API_KEY="your-misp-key"
export OTX_API_KEY="your-otx-key"
export HYPOTHESIS_PROFILE="ci"
```

### Check Services
```bash
# MongoDB
mongosh --eval "db.adminCommand({ping: 1})"

# Redis
redis-cli ping

# All services
docker-compose -f docker-compose.ci.yml ps
```

## 🐛 Debugging

### Run Single Test
```bash
pytest tests/test_api.py::test_analyze_url -v
```

### Run with Debug Output
```bash
pytest tests/ -v -s --log-cli-level=DEBUG
```

### Run Failed Tests Only
```bash
pytest --lf                        # Last failed
pytest --ff                        # Failed first
```

### Show Test Duration
```bash
pytest tests/ --durations=10       # Slowest 10 tests
```

## 📦 Docker Commands

### Build Image
```bash
docker build -t phishing-detection-backend .
```

### Run Container
```bash
docker run -p 8000:8000 phishing-detection-backend
```

### Test Image
```bash
docker run --rm phishing-detection-backend python --version
docker run --rm phishing-detection-backend pytest --version
```

## 🔍 CI Status

### Check Workflow Status
```bash
gh workflow list                   # List workflows
gh run list                        # List runs
gh run view                        # View latest run
gh run watch                       # Watch current run
```

### Download Artifacts
```bash
gh run download                    # Download all artifacts
gh run download --name coverage-report-backend-unit
```

### View Logs
```bash
gh run view --log                  # View logs
gh run view --log-failed           # Failed jobs only
```

## 📈 Performance

### Profile Tests
```bash
pytest tests/ --profile
pytest tests/ --profile-svg
```

### Parallel Execution
```bash
pytest tests/ -n auto              # Auto-detect CPUs
pytest tests/ -n 4                 # Use 4 workers
```

### Fast Fail
```bash
pytest tests/ -x                   # Stop on first failure
pytest tests/ --maxfail=3          # Stop after 3 failures
```

## 🎯 Test Markers

### Run by Marker
```bash
pytest -m unit                     # Unit tests only
pytest -m integration              # Integration tests only
pytest -m "not slow"               # Skip slow tests
pytest -m "unit or integration"    # Multiple markers
```

### List Markers
```bash
pytest --markers
```

## 📝 Common Issues

### Issue: MongoDB not running
```bash
docker run -d -p 27017:27017 mongo:7.0
```

### Issue: Redis not running
```bash
docker run -d -p 6379:6379 redis:7-alpine
```

### Issue: Port already in use
```bash
# Find process
lsof -i :27017                     # Mac/Linux
netstat -ano | findstr :27017      # Windows

# Kill process
kill -9 <PID>                      # Mac/Linux
taskkill /PID <PID> /F             # Windows
```

### Issue: Import errors
```bash
pip install -r requirements.txt
pip install -e .
```

### Issue: Coverage not generated
```bash
pytest tests/ --cov=app --cov-report=html --cov-report=term
```

## 🔐 Security

### Check Dependencies
```bash
safety check --json
pip-audit
```

### Scan Code
```bash
bandit -r app/ -f json
```

### Update Dependencies
```bash
pip list --outdated
pip install --upgrade <package>
```

## 📚 Documentation

### Generate API Docs
```bash
cd phishing-detection-system
python -m pydoc -w app
```

### View Coverage Report
```bash
python -m http.server 8080 -d htmlcov
```

## 🎨 Code Formatting

### Format All Code
```bash
black .
isort .
```

### Check Before Commit
```bash
black --check . && isort --check-only . && flake8 app/ tests/
```

### Pre-commit Hook
```bash
pip install pre-commit
pre-commit install
pre-commit run --all-files
```

## 🚦 CI Pipeline Stages

| Stage | Duration | Command |
|-------|----------|---------|
| Lint | 2-3 min | `black --check . && flake8 app/` |
| Unit Tests | 5-7 min | `pytest tests/ -m "not integration"` |
| Integration | 3-5 min | `pytest tests/test_api_integration.py` |
| Property | 8-15 min | `pytest tests/test_property_based_*.py` |
| E2E | 7-9 min | `pytest tests/test_email_plugin_e2e.py` |
| Security | 2-3 min | `safety check && bandit -r app/` |
| Docker | 5-8 min | `docker build .` |

**Total**: ~15-20 minutes

## 💡 Tips

1. **Run linting first**: Fastest feedback
2. **Use markers**: Run specific test types
3. **Parallel execution**: Speed up tests
4. **Cache dependencies**: Faster installs
5. **Mock external APIs**: Reliable tests
6. **Use CI profile**: Faster property tests
7. **Check coverage**: Maintain >90%
8. **Fix warnings**: Keep output clean

## 🔗 Useful Links

- [GitHub Actions Docs](https://docs.github.com/en/actions)
- [Pytest Docs](https://docs.pytest.org/)
- [Hypothesis Docs](https://hypothesis.readthedocs.io/)
- [Codecov Docs](https://docs.codecov.com/)
- [Black Docs](https://black.readthedocs.io/)
- [Flake8 Docs](https://flake8.pycqa.org/)

## 📞 Support

- Check logs: `gh run view --log`
- View artifacts: `gh run download`
- CI Guide: `CI_PIPELINE_GUIDE.md`
- Workflow README: `.github/workflows/README.md`

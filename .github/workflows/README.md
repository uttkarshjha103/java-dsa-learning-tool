# Continuous Integration Pipeline

This directory contains the CI/CD pipeline configuration for the Phishing Detection System.

## Overview

The CI pipeline is implemented using GitHub Actions and runs automatically on:
- Push to `main` or `develop` branches
- Pull requests targeting `main` or `develop` branches

## Pipeline Stages

### 1. Code Quality & Linting (`lint`)
**Purpose**: Ensure code quality and consistency across the codebase

**Checks**:
- **Black**: Python code formatting
- **isort**: Import statement sorting
- **Flake8**: Python linting (PEP 8 compliance)
- **MyPy**: Static type checking
- **ESLint**: JavaScript/TypeScript linting for browser extension

**Duration**: ~2-3 minutes

### 2. Unit Tests - Backend (`unit-tests-backend`)
**Purpose**: Validate individual components and functions

**Features**:
- Runs all unit tests with >90% coverage target
- Uses MongoDB and Redis services
- Generates coverage reports (XML, HTML, terminal)
- Uploads coverage to Codecov
- Excludes integration and E2E tests

**Test Files Included**:
- Detection engine tests
- API endpoint tests
- Database and cache tests
- Authentication tests
- Model tests

**Duration**: ~5-7 minutes

### 3. Integration Tests (`integration-tests`)
**Purpose**: Test interactions between components and external services

**Features**:
- Tests API endpoint integration
- Tests database operations
- Tests cache interactions
- Tests external API mocking

**Test Files**:
- `test_api_integration.py`
- `test_report_endpoint_integration.py`

**Duration**: ~3-5 minutes

### 4. Property-Based Tests (`property-tests`)
**Purpose**: Validate universal properties across all inputs using Hypothesis

**Features**:
- Uses Hypothesis library for generative testing
- Tests core algorithms with random inputs
- Validates invariants and properties
- Runs with CI-optimized profile (50 examples)
- 20-minute timeout for thorough testing

**Test Files**:
- `test_property_based_core_algorithms.py`
- `test_property_based_enhanced.py`

**Duration**: ~8-15 minutes

### 5. E2E Tests - Browser Extension (`e2e-extension`)
**Purpose**: Test browser extension functionality end-to-end

**Features**:
- Builds extension with webpack
- Runs Jest tests
- Generates coverage reports
- Uploads built extension as artifact

**Duration**: ~3-4 minutes

### 6. E2E Tests - Email Plugin (`e2e-email-plugin`)
**Purpose**: Test email plugin integration with Gmail/Outlook APIs

**Features**:
- Tests email content extraction
- Tests phishing detection in emails
- Tests user notification flow

**Test Files**:
- `test_email_plugin_e2e.py`

**Duration**: ~4-5 minutes

### 7. Security Scanning (`security-scan`)
**Purpose**: Identify security vulnerabilities in dependencies and code

**Tools**:
- **Safety**: Checks Python dependencies for known vulnerabilities
- **Bandit**: Static security analysis for Python code

**Duration**: ~2-3 minutes

### 8. Build Docker Images (`docker-build`)
**Purpose**: Validate Docker build process and create deployable artifacts

**Features**:
- Builds backend Docker image
- Tests image functionality
- Saves image as artifact (7-day retention)
- Only runs after unit and integration tests pass

**Duration**: ~5-8 minutes

### 9. Test Results Summary (`test-summary`)
**Purpose**: Aggregate and display test results

**Features**:
- Downloads all test artifacts
- Generates summary in GitHub Actions UI
- Always runs (even if tests fail)

**Duration**: ~1 minute

## Total Pipeline Duration

**Parallel Execution**: Most jobs run in parallel after linting
**Estimated Total Time**: 15-20 minutes (depending on test complexity)

## Environment Variables

The following environment variables are required for tests:

```yaml
MONGODB_URL: mongodb://localhost:27017
REDIS_URL: redis://localhost:6379
GEMINI_API_KEY: test_key_for_ci
MISP_URL: http://test-misp.local
MISP_API_KEY: test_misp_key
OTX_API_KEY: test_otx_key
```

## Caching Strategy

The pipeline uses caching to speed up builds:

1. **Python Dependencies**: Cached using `actions/setup-python@v5` with `cache: 'pip'`
2. **Node Dependencies**: Cached using `actions/setup-node@v4` with `cache: 'npm'`
3. **Docker Layers**: Cached using `docker/setup-buildx-action@v3`

## Coverage Reporting

Coverage reports are uploaded to Codecov with different flags:
- `backend-unit`: Unit test coverage
- `backend-integration`: Integration test coverage
- `property-based`: Property-based test coverage
- `extension`: Browser extension coverage
- `email-plugin-e2e`: Email plugin E2E coverage

## Artifacts

The pipeline generates the following artifacts:

1. **coverage-report-backend-unit**: HTML coverage report for backend unit tests
2. **hypothesis-database**: Hypothesis test database for reproducibility
3. **extension-build**: Built browser extension
4. **security-reports**: Security scan results
5. **docker-images**: Built Docker images (7-day retention)

## Running Tests Locally

### Backend Tests

```bash
cd phishing-detection-system

# Install dependencies
pip install -r requirements.txt

# Run all tests
pytest tests/ -v

# Run unit tests only
pytest tests/ -v -m "not integration and not e2e"

# Run with coverage
pytest tests/ -v --cov=app --cov-report=html

# Run property-based tests
pytest tests/test_property_based_*.py -v --hypothesis-show-statistics
```

### Extension Tests

```bash
cd phishing-detection-extension

# Install dependencies
npm ci

# Run tests
npm test

# Run tests with coverage
npm test -- --coverage

# Run linting
npm run lint
```

### Linting

```bash
cd phishing-detection-system

# Format code
black .
isort .

# Check formatting
black --check .
isort --check-only .

# Run linting
flake8 app/ tests/ --max-line-length=120

# Type checking
mypy app/ --ignore-missing-imports
```

## Troubleshooting

### Tests Failing in CI but Passing Locally

1. **Check environment variables**: Ensure all required env vars are set
2. **Check service availability**: MongoDB and Redis must be healthy
3. **Check Python/Node versions**: Match versions with CI configuration
4. **Check dependencies**: Run `pip install -r requirements.txt` or `npm ci`

### Slow Property-Based Tests

Property-based tests can be slow. To speed them up:
1. Use the CI profile: `HYPOTHESIS_PROFILE=ci pytest ...`
2. Reduce `max_examples` in test decorators
3. Add `deadline=None` for tests that need more time

### Coverage Not Uploading

1. Check Codecov token is set in repository secrets
2. Verify coverage files are generated correctly
3. Check network connectivity to Codecov

### Docker Build Failures

1. Check Dockerfile syntax
2. Verify all dependencies are in requirements.txt
3. Test build locally: `docker build -t test .`

## Maintenance

### Updating Dependencies

1. Update `requirements.txt` for Python dependencies
2. Update `package.json` for Node dependencies
3. Update action versions in workflow files
4. Test locally before committing

### Adding New Tests

1. Add test files to appropriate directory
2. Use pytest markers: `@pytest.mark.unit`, `@pytest.mark.integration`, etc.
3. Update this README if adding new test categories
4. Ensure tests run in CI environment

### Modifying Pipeline

1. Edit `.github/workflows/ci.yml`
2. Test changes in a feature branch
3. Monitor pipeline execution
4. Update this README with changes

## Best Practices

1. **Keep tests fast**: Unit tests should run in <5 minutes
2. **Use mocks**: Mock external services in unit tests
3. **Parallel execution**: Design tests to run in parallel
4. **Clear naming**: Use descriptive test names
5. **Coverage targets**: Maintain >90% coverage for core logic
6. **Property tests**: Use property-based testing for algorithms
7. **Security first**: Run security scans on every commit

## CI/CD Workflow

```
┌─────────────────┐
│   Code Push     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Lint & QA     │ (2-3 min)
└────────┬────────┘
         │
         ├──────────────────────────────────┐
         │                                  │
         ▼                                  ▼
┌─────────────────┐              ┌─────────────────┐
│  Unit Tests     │ (5-7 min)    │  Integration    │ (3-5 min)
└────────┬────────┘              └────────┬────────┘
         │                                  │
         ├──────────────────────────────────┤
         │                                  │
         ▼                                  ▼
┌─────────────────┐              ┌─────────────────┐
│ Property Tests  │ (8-15 min)   │  E2E Tests      │ (7-9 min)
└────────┬────────┘              └────────┬────────┘
         │                                  │
         ├──────────────────────────────────┤
         │                                  │
         ▼                                  ▼
┌─────────────────┐              ┌─────────────────┐
│ Security Scan   │ (2-3 min)    │ Docker Build    │ (5-8 min)
└────────┬────────┘              └────────┬────────┘
         │                                  │
         └──────────────┬───────────────────┘
                        │
                        ▼
                ┌─────────────────┐
                │  Test Summary   │ (1 min)
                └─────────────────┘
```

## Automated Testing Enhancements

### Additional Workflows

Beyond the main CI pipeline, the following automated testing workflows are available:

#### 1. Scheduled Testing (`scheduled-tests.yml`)
- **Nightly builds**: Comprehensive test suite at 2 AM UTC daily
- **Weekly tests**: Extended testing with benchmarks every Sunday at 3 AM UTC
- **Flaky test detection**: Identifies unreliable tests
- **Automated notifications**: Slack and GitHub notifications

#### 2. Deployment Gates (`deployment-gate.yml`)
- **Quality gate**: Code complexity and maintainability checks
- **Coverage gate**: Enforces 90% minimum test coverage
- **Performance gate**: Validates response time requirements
- **Security gate**: Scans for vulnerabilities
- **Automated PR comments**: Detailed gate results on pull requests

#### 3. Performance Regression Detection (`performance-regression.yml`)
- **Baseline comparison**: Compares performance against main branch
- **Regression alerts**: Flags performance degradation >10%
- **Historical tracking**: Stores benchmarks in GitHub Pages
- **Memory profiling**: Tracks memory usage patterns

### Test Data Generation

Automated test data generation for comprehensive testing:

```bash
python scripts/generate_test_data.py --urls 500 --emails 200 --sms 100
```

Generates realistic phishing and legitimate samples for:
- URLs (typosquatting, homographs, suspicious TLDs)
- Emails (phishing tactics, legitimate patterns)
- SMS messages (smishing, OTP messages)

### Test Environment Management

Automated environment setup and teardown:

```bash
# Set up test environment
python scripts/test_environment_manager.py setup --env ci

# Tear down test environment
python scripts/test_environment_manager.py teardown --env ci
```

Manages:
- MongoDB service (version 7.0)
- Redis service (version 7-alpine)
- Database initialization
- Health checks

### Complete Documentation

For detailed information on automated testing features, see:
- **[Automated Testing Guide](../phishing-detection-system/AUTOMATED_TESTING_GUIDE.md)**: Complete guide to all automated testing features

## Support

For issues with the CI pipeline:
1. Check GitHub Actions logs
2. Review this README and the Automated Testing Guide
3. Check test output and error messages
4. Review flaky test reports
5. Contact the development team

## References

- [GitHub Actions Documentation](https://docs.github.com/en/actions)
- [Pytest Documentation](https://docs.pytest.org/)
- [Hypothesis Documentation](https://hypothesis.readthedocs.io/)
- [Codecov Documentation](https://docs.codecov.com/)
- [Automated Testing Guide](../phishing-detection-system/AUTOMATED_TESTING_GUIDE.md)

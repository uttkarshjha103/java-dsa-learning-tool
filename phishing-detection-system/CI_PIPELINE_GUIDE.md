# CI Pipeline Implementation Guide

## Overview

This document describes the Continuous Integration (CI) pipeline implementation for the Phishing Detection System. The pipeline ensures code quality, runs comprehensive tests, and validates security before deployment.

## Pipeline Architecture

### Workflow File Location
`.github/workflows/ci.yml`

### Trigger Events
- **Push**: Commits to `main` or `develop` branches
- **Pull Request**: PRs targeting `main` or `develop` branches

### Execution Strategy
- **Parallel Execution**: Most jobs run in parallel after linting
- **Dependency Chain**: Some jobs depend on others (e.g., Docker build depends on tests)
- **Fail Fast**: Pipeline stops on critical failures

## Pipeline Stages

### Stage 1: Code Quality & Linting (2-3 minutes)

**Purpose**: Ensure code consistency and quality standards

**Tools**:
- **Black**: Python code formatter (PEP 8)
- **isort**: Import statement organizer
- **Flake8**: Python linter
- **MyPy**: Static type checker
- **ESLint**: JavaScript/TypeScript linter

**Configuration**:
```yaml
- Black: Default configuration
- Flake8: Max line length 120, ignore E203, W503
- MyPy: Ignore missing imports
- ESLint: Standard configuration
```

**Local Execution**:
```bash
# Format code
black .
isort .

# Check formatting
black --check .
isort --check-only .

# Lint
flake8 app/ tests/ --max-line-length=120 --extend-ignore=E203,W503

# Type check
mypy app/ --ignore-missing-imports
```

### Stage 2: Unit Tests - Backend (5-7 minutes)

**Purpose**: Test individual components in isolation

**Coverage Target**: >90% for core logic

**Services Required**:
- MongoDB 7.0
- Redis 7-alpine

**Test Execution**:
```bash
pytest tests/ \
  -v \
  --cov=app \
  --cov-report=xml \
  --cov-report=html \
  -m "not integration and not e2e"
```

**Coverage Reports**:
- XML format → Codecov
- HTML format → Artifact
- Terminal output → Console

**Test Categories**:
- Detection engine tests
- API endpoint tests
- Database operations
- Cache operations
- Authentication/authorization
- Model tests

### Stage 3: Integration Tests (3-5 minutes)

**Purpose**: Test component interactions and API endpoints

**Services Required**:
- MongoDB 7.0
- Redis 7-alpine

**Test Files**:
- `test_api_integration.py`
- `test_report_endpoint_integration.py`

**Test Scenarios**:
- End-to-end API flows
- Database persistence
- Cache integration
- External API mocking

### Stage 4: Property-Based Tests (8-15 minutes)

**Purpose**: Validate universal properties with generated inputs

**Framework**: Hypothesis

**Configuration**:
```ini
[hypothesis:ci]
max_examples = 50
deadline = 5000
derandomize = True
print_blob = True
```

**Test Files**:
- `test_property_based_core_algorithms.py`
- `test_property_based_enhanced.py`

**Properties Tested**:
- URL analysis consistency
- Detection result validity
- Cache behavior
- Domain clustering
- Feedback processing

**Timeout**: 20 minutes (allows thorough testing)

### Stage 5: E2E Tests - Browser Extension (3-4 minutes)

**Purpose**: Test browser extension functionality

**Framework**: Jest

**Test Execution**:
```bash
cd phishing-detection-extension
npm ci
npm run build
npm test -- --coverage
```

**Test Coverage**:
- URL interception
- Threat alerts
- User feedback
- Local caching
- Offline mode

**Artifacts**:
- Built extension (dist/)
- Coverage report

### Stage 6: E2E Tests - Email Plugin (4-5 minutes)

**Purpose**: Test email plugin integration

**Services Required**:
- MongoDB 7.0
- Redis 7-alpine

**Test File**: `test_email_plugin_e2e.py`

**Test Scenarios**:
- Email content extraction
- Phishing detection
- Link highlighting
- User notifications

### Stage 7: Security Scanning (2-3 minutes)

**Purpose**: Identify security vulnerabilities

**Tools**:
- **Safety**: Dependency vulnerability scanner
- **Bandit**: Python security linter

**Execution**:
```bash
# Check dependencies
safety check --json

# Scan code
bandit -r app/ -f json -o bandit-report.json
```

**Reports**: Uploaded as artifacts

### Stage 8: Docker Build (5-8 minutes)

**Purpose**: Validate Docker build and create deployable image

**Dependencies**: Runs after unit and integration tests pass

**Process**:
1. Set up Docker Buildx
2. Build backend image
3. Test image functionality
4. Save image as artifact

**Image Tag**: `phishing-detection-backend:${GITHUB_SHA}`

**Retention**: 7 days

### Stage 9: Test Summary (1 minute)

**Purpose**: Aggregate results and generate summary

**Features**:
- Downloads all artifacts
- Generates GitHub Actions summary
- Always runs (even on failure)

## Environment Configuration

### Required Environment Variables

```yaml
MONGODB_URL: mongodb://localhost:27017
REDIS_URL: redis://localhost:6379
GEMINI_API_KEY: <your-api-key>
MISP_URL: <misp-instance-url>
MISP_API_KEY: <misp-api-key>
OTX_API_KEY: <otx-api-key>
HYPOTHESIS_PROFILE: ci
```

### GitHub Secrets

Add these secrets to your repository:
- `CODECOV_TOKEN`: For coverage uploads
- `GEMINI_API_KEY`: For NLP tests (optional, can use mock)

## Caching Strategy

### Python Dependencies
```yaml
- uses: actions/setup-python@v5
  with:
    cache: 'pip'
```

### Node Dependencies
```yaml
- uses: actions/setup-node@v4
  with:
    cache: 'npm'
```

### Docker Layers
```yaml
- uses: docker/setup-buildx-action@v3
```

**Benefits**:
- Faster builds (2-3x speedup)
- Reduced network usage
- Consistent environments

## Coverage Reporting

### Codecov Integration

**Flags**:
- `backend-unit`: Unit test coverage
- `backend-integration`: Integration test coverage
- `property-based`: Property-based test coverage
- `extension`: Browser extension coverage
- `email-plugin-e2e`: Email plugin coverage

**Configuration**:
```yaml
- uses: codecov/codecov-action@v4
  with:
    file: ./coverage.xml
    flags: backend-unit
    name: backend-unit-tests
```

### Coverage Thresholds

- **Core Logic**: >90%
- **API Endpoints**: >85%
- **Utilities**: >80%
- **Overall**: >85%

## Artifacts

### Generated Artifacts

1. **coverage-report-backend-unit**
   - HTML coverage report
   - Retention: 30 days

2. **hypothesis-database**
   - Test case database
   - Retention: 30 days

3. **extension-build**
   - Built browser extension
   - Retention: 30 days

4. **security-reports**
   - Safety and Bandit reports
   - Retention: 90 days

5. **docker-images**
   - Built Docker images
   - Retention: 7 days

## Local Testing

### Quick Start

```bash
# Start services
docker-compose -f docker-compose.ci.yml up -d

# Run all tests (Linux/Mac)
cd phishing-detection-system
chmod +x scripts/run_ci_tests.sh
./scripts/run_ci_tests.sh

# Run all tests (Windows)
cd phishing-detection-system
.\scripts\run_ci_tests.ps1
```

### Individual Test Stages

```bash
# Linting
black --check .
flake8 app/ tests/

# Unit tests
pytest tests/ -m "not integration and not e2e"

# Integration tests
pytest tests/test_api_integration.py

# Property-based tests
HYPOTHESIS_PROFILE=ci pytest tests/test_property_based_*.py

# E2E tests
pytest tests/test_email_plugin_e2e.py
```

## Performance Optimization

### Parallel Execution

Jobs run in parallel after linting:
```
lint → [unit-tests, integration-tests, property-tests, e2e-tests, security-scan]
```

### Test Optimization

1. **Use markers**: Separate unit, integration, and e2e tests
2. **Mock external services**: Reduce network calls
3. **Optimize fixtures**: Use session-scoped fixtures
4. **Parallel pytest**: Use `pytest-xdist` for parallel execution

### Cache Optimization

1. **Dependency caching**: Reduces install time by 60%
2. **Docker layer caching**: Speeds up builds by 50%
3. **Hypothesis database**: Reuses test cases

## Troubleshooting

### Common Issues

#### 1. Tests Pass Locally but Fail in CI

**Causes**:
- Environment variable differences
- Service availability
- Timing issues
- Python/Node version mismatch

**Solutions**:
```bash
# Match CI environment
export HYPOTHESIS_PROFILE=ci
export MONGODB_URL=mongodb://localhost:27017

# Use CI docker-compose
docker-compose -f docker-compose.ci.yml up -d

# Run tests
./scripts/run_ci_tests.sh
```

#### 2. Slow Property-Based Tests

**Causes**:
- Too many examples
- Complex generators
- Slow operations

**Solutions**:
```python
# Reduce examples for CI
@given(st.text())
@settings(max_examples=50 if os.getenv('CI') else 100)
def test_property():
    pass
```

#### 3. Coverage Not Uploading

**Causes**:
- Missing Codecov token
- Network issues
- Invalid coverage file

**Solutions**:
1. Check `CODECOV_TOKEN` secret
2. Verify coverage.xml exists
3. Check Codecov logs

#### 4. Docker Build Failures

**Causes**:
- Missing dependencies
- Dockerfile syntax errors
- Build context issues

**Solutions**:
```bash
# Test locally
docker build -t test .

# Check logs
docker build --progress=plain -t test .
```

### Debug Mode

Enable debug logging in workflow:
```yaml
env:
  ACTIONS_STEP_DEBUG: true
  ACTIONS_RUNNER_DEBUG: true
```

## Maintenance

### Weekly Tasks
- Review test execution times
- Check coverage trends
- Update dependencies
- Review security scan results

### Monthly Tasks
- Update action versions
- Review and optimize slow tests
- Update documentation
- Audit security findings

### Quarterly Tasks
- Review pipeline architecture
- Evaluate new tools
- Update Python/Node versions
- Performance benchmarking

## Best Practices

### Test Design
1. **Fast unit tests**: <5 minutes total
2. **Isolated tests**: No shared state
3. **Clear naming**: Descriptive test names
4. **Proper mocking**: Mock external services
5. **Property testing**: Use for algorithms

### CI Configuration
1. **Fail fast**: Stop on critical errors
2. **Parallel execution**: Maximize parallelism
3. **Caching**: Cache dependencies
4. **Artifacts**: Save important outputs
5. **Notifications**: Alert on failures

### Security
1. **Scan dependencies**: Every commit
2. **Scan code**: Every commit
3. **Secrets management**: Use GitHub secrets
4. **Audit logs**: Review regularly
5. **Update regularly**: Keep tools current

## Metrics and Monitoring

### Key Metrics

1. **Pipeline Duration**: Target <20 minutes
2. **Test Success Rate**: Target >95%
3. **Coverage**: Target >90%
4. **Security Issues**: Target 0 critical

### Monitoring

- GitHub Actions dashboard
- Codecov dashboard
- Security scan reports
- Test execution trends

## Future Enhancements

### Planned Improvements

1. **Performance testing**: Add load tests
2. **Visual regression**: Screenshot comparison
3. **Accessibility testing**: WCAG compliance
4. **Deployment automation**: CD pipeline
5. **Canary deployments**: Gradual rollouts

### Under Consideration

1. **Matrix testing**: Multiple Python versions
2. **Browser testing**: Multiple browsers
3. **Mobile testing**: Extension on mobile
4. **Chaos testing**: Resilience testing

## Support and Resources

### Documentation
- [GitHub Actions Docs](https://docs.github.com/en/actions)
- [Pytest Documentation](https://docs.pytest.org/)
- [Hypothesis Documentation](https://hypothesis.readthedocs.io/)

### Internal Resources
- `.github/workflows/README.md`: Workflow documentation
- `scripts/run_ci_tests.sh`: Local test runner
- `pytest.ini`: Pytest configuration

### Getting Help
1. Check GitHub Actions logs
2. Review this guide
3. Check test output
4. Contact DevOps team

## Conclusion

This CI pipeline ensures:
- ✅ Code quality and consistency
- ✅ Comprehensive test coverage
- ✅ Security vulnerability detection
- ✅ Fast feedback loops
- ✅ Reliable deployments

The pipeline is designed to be:
- **Fast**: <20 minutes total
- **Reliable**: Consistent results
- **Comprehensive**: All test types
- **Maintainable**: Clear documentation
- **Scalable**: Parallel execution

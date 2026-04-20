# Automated Testing in CI/CD - Complete Guide

## Overview

This document describes the comprehensive automated testing setup for the Phishing Detection System, including scheduled tests, deployment gates, performance regression detection, flaky test detection, and test result notifications.

## Table of Contents

1. [Scheduled Testing](#scheduled-testing)
2. [Deployment Gates](#deployment-gates)
3. [Performance Regression Detection](#performance-regression-detection)
4. [Flaky Test Detection](#flaky-test-detection)
5. [Test Notifications](#test-notifications)
6. [Test Data Generation](#test-data-generation)
7. [Test Environment Management](#test-environment-management)
8. [Configuration](#configuration)
9. [Troubleshooting](#troubleshooting)

---

## Scheduled Testing

### Overview

Automated tests run on a schedule to catch issues early and maintain code quality.

### Schedules

#### Nightly Tests
- **Schedule**: Every day at 2 AM UTC
- **Duration**: ~45 minutes
- **Scope**: Comprehensive test suite (unit, integration, property-based)
- **Purpose**: Catch regressions early

#### Weekly Tests
- **Schedule**: Every Sunday at 3 AM UTC
- **Duration**: ~90 minutes
- **Scope**: Full test suite + performance benchmarks
- **Purpose**: Deep quality analysis and performance tracking

### Workflow File

`.github/workflows/scheduled-tests.yml`

### Manual Trigger

You can manually trigger scheduled tests:

```bash
# Via GitHub CLI
gh workflow run scheduled-tests.yml -f test_type=nightly

# Via GitHub UI
Actions → Scheduled Testing & Quality Checks → Run workflow
```

### Test Types

1. **Nightly Tests**
   - All unit tests
   - All integration tests
   - Property-based tests (CI profile)
   - Coverage reporting
   - Test report generation

2. **Weekly Tests**
   - All tests from nightly
   - Performance benchmarks
   - Load testing
   - Memory profiling
   - Benchmark comparison

### Artifacts Generated

- `nightly-test-reports/`: JSON and HTML test reports
- `weekly-test-reports/`: Extended reports with benchmarks
- `flaky-test-report/`: Flaky test detection results
- Coverage reports uploaded to Codecov

---

## Deployment Gates

### Overview

Quality gates that must pass before code can be deployed to production.

### Gates

#### 1. Quality Gate
- **Checks**: Code complexity, maintainability
- **Tools**: Radon (complexity analysis)
- **Thresholds**:
  - Max complexity: 10 (per function)
  - Min maintainability: 65 (per file)

#### 2. Coverage Gate
- **Checks**: Test coverage percentage
- **Threshold**: 90% minimum coverage
- **Scope**: All application code

#### 3. Performance Gate
- **Checks**: Response time benchmarks
- **Threshold**: <100ms for URL analysis
- **Comparison**: Against baseline performance

#### 4. Security Gate
- **Checks**: Dependency vulnerabilities, security issues
- **Tools**: Safety, Bandit
- **Threshold**: Zero critical/high severity issues

### Workflow File

`.github/workflows/deployment-gate.yml`

### Triggers

- Pull requests to `main` or `production` branches
- Pushes to `main` or `production` branches

### Gate Results

Results are posted as:
- PR comments with detailed breakdown
- GitHub Actions summary
- Deployment decision (approve/block)

### Example Output

```
🚀 Deployment Gate Results

| Gate | Status |
|------|--------|
| Quality | ✅ success |
| Coverage (92.5%) | ✅ success |
| Performance | ✅ success |
| Security | ✅ success |

✅ Deployment Approved
All quality gates passed. This PR is ready to merge and deploy.
```

---

## Performance Regression Detection

### Overview

Automatically detects performance regressions by comparing current performance against baseline.

### Workflow File

`.github/workflows/performance-regression.yml`

### How It Works

1. **Baseline Capture**: Performance benchmarks from `main` branch
2. **Current Measurement**: Benchmarks from PR/current branch
3. **Comparison**: Statistical comparison of metrics
4. **Alert**: Comment on PR if regression detected

### Regression Threshold

- **Warning**: >10% slower than baseline
- **Failure**: >50% slower than baseline

### Metrics Tracked

- Mean response time
- P95 response time
- P99 response time
- Memory usage
- Throughput (requests/second)

### Example Output

```
📊 Performance Comparison

⚠️ Performance Regressions Detected

| Test | Baseline | Current | Change |
|------|----------|---------|--------|
| test_url_analysis | 45.23ms | 68.45ms | +51.3% |

Action Required: Please investigate and optimize the affected code.
```

### Performance Dashboard

Benchmark results are stored in GitHub Pages for historical tracking:
- URL: `https://<username>.github.io/<repo>/dev/bench/`
- Updated on every push to `main`

---

## Flaky Test Detection

### Overview

Identifies tests with inconsistent results (sometimes pass, sometimes fail).

### Detection Method

1. Run entire test suite 5 times
2. Track outcomes for each test
3. Identify tests with mixed results
4. Generate report and create GitHub issue

### Workflow

Part of `scheduled-tests.yml` workflow

### Flaky Test Report

```json
{
  "total_flaky_tests": 2,
  "flaky_tests": [
    {
      "test": "tests/test_api.py::test_concurrent_requests",
      "pass_count": 3,
      "fail_count": 2,
      "outcomes": ["passed", "passed", "failed", "passed", "failed"]
    }
  ]
}
```

### Automatic Issue Creation

When flaky tests are detected, a GitHub issue is automatically created:

**Title**: `Flaky Tests Detected - 2024-01-15`

**Labels**: `flaky-test`, `testing`, `bug`

**Body**:
```
⚠️ Flaky Tests Detected

Found 2 flaky test(s) in scheduled run:

- `tests/test_api.py::test_concurrent_requests`
  - Passed: 3/5, Failed: 2/5

Action Required: Please investigate and fix these flaky tests.
```

---

## Test Notifications

### Overview

Automated notifications sent to team channels when tests complete.

### Notification Channels

#### 1. Slack
- **Webhook**: Configured via `SLACK_WEBHOOK_URL` secret
- **Format**: Rich message with status, links, and details
- **Triggers**: Nightly tests, weekly tests, deployment gates

#### 2. GitHub
- **Summary**: Posted to GitHub Actions summary
- **PR Comments**: Detailed results on pull requests
- **Issues**: Created for flaky tests and failures

#### 3. Email (Optional)
- Configure via GitHub Actions email notifications
- Settings → Notifications → Actions

### Slack Message Format

```json
{
  "text": "Phishing Detection System - Nightly Test Results",
  "attachments": [
    {
      "color": "good",
      "fields": [
        {"title": "Status", "value": "✅ SUCCESS"},
        {"title": "Test Type", "value": "nightly"},
        {"title": "Repository", "value": "org/repo"},
        {"title": "Workflow", "value": "<link>"}
      ]
    }
  ]
}
```

### Configuration

Add Slack webhook URL to repository secrets:

```bash
# Via GitHub CLI
gh secret set SLACK_WEBHOOK_URL --body "https://hooks.slack.com/services/..."

# Via GitHub UI
Settings → Secrets and variables → Actions → New repository secret
```

---

## Test Data Generation

### Overview

Automated generation of realistic test data for comprehensive testing.

### Script

`scripts/generate_test_data.py`

### Usage

```bash
# Generate default test data
python scripts/generate_test_data.py

# Custom configuration
python scripts/generate_test_data.py \
  --output test_data.json \
  --urls 500 \
  --emails 200 \
  --sms 100 \
  --seed 42
```

### Generated Data

1. **Phishing URLs**
   - Typosquatting domains
   - Suspicious TLDs
   - Homograph attacks
   - URL shorteners

2. **Legitimate URLs**
   - Real domain patterns
   - Common paths
   - Valid SSL certificates

3. **Phishing Emails**
   - Urgency keywords
   - Spoofed senders
   - Malicious links
   - Social engineering tactics

4. **Legitimate Emails**
   - Transactional emails
   - Newsletters
   - Receipts
   - Confirmations

5. **SMS Messages**
   - Phishing SMS (smishing)
   - Legitimate OTP messages
   - Delivery notifications

### Output Format

```json
{
  "generated_at": "2024-01-15T10:30:00",
  "seed": 42,
  "statistics": {
    "total_urls": 500,
    "phishing_urls": 250,
    "legitimate_urls": 250
  },
  "urls": [...],
  "emails": [...],
  "sms_messages": [...]
}
```

### Integration with Tests

```python
import json

# Load test data
with open('test_data.json', 'r') as f:
    test_data = json.load(f)

# Use in tests
@pytest.mark.parametrize("url_data", test_data['urls'])
def test_url_detection(url_data):
    result = analyze_url(url_data['url'])
    assert result.verdict == url_data['label']
```

---

## Test Environment Management

### Overview

Automated setup and teardown of test environments.

### Script

`scripts/test_environment_manager.py`

### Usage

```bash
# Set up test environment
python scripts/test_environment_manager.py setup --env ci

# Tear down test environment
python scripts/test_environment_manager.py teardown --env ci

# Get environment configuration
python scripts/test_environment_manager.py config --env ci
```

### Managed Services

1. **MongoDB**
   - Version: 7.0
   - Port: 27017
   - Health check: `mongosh --eval 'db.adminCommand({ping: 1})'`

2. **Redis**
   - Version: 7-alpine
   - Port: 6379
   - Health check: `redis-cli ping`

### Environment Types

- `ci`: CI/CD environment (GitHub Actions)
- `local`: Local development environment
- `staging`: Staging environment

### Docker Compose Alternative

```bash
# Start services
docker-compose -f docker-compose.ci.yml up -d

# Stop services
docker-compose -f docker-compose.ci.yml down
```

---

## Configuration

### Required Secrets

Add these secrets to your GitHub repository:

```bash
# Slack notifications
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/...

# API keys for testing
GEMINI_API_KEY_TEST=your_test_api_key

# Codecov (optional, for coverage reporting)
CODECOV_TOKEN=your_codecov_token
```

### Environment Variables

Set in workflow files or repository settings:

```yaml
env:
  PYTHON_VERSION: '3.11'
  NODE_VERSION: '18'
  MIN_COVERAGE: 90
  MAX_RESPONSE_TIME_MS: 100
  MAX_ERROR_RATE: 0.01
```

### Hypothesis Profiles

Configure in `pytest.ini`:

```ini
[pytest]
hypothesis_profile = ci

[hypothesis]
ci:
  max_examples = 50
  deadline = 1000
  
weekly:
  max_examples = 200
  deadline = 2000
```

---

## Troubleshooting

### Common Issues

#### 1. Tests Timing Out

**Symptom**: Tests exceed timeout limits

**Solutions**:
- Increase timeout in workflow: `timeout-minutes: 60`
- Optimize slow tests
- Use `@pytest.mark.slow` to skip in CI

#### 2. Flaky Tests

**Symptom**: Tests pass/fail inconsistently

**Solutions**:
- Check for race conditions
- Add proper waits/sleeps
- Use `pytest-rerunfailures`: `@pytest.mark.flaky(reruns=3)`

#### 3. Service Health Checks Failing

**Symptom**: MongoDB/Redis not ready

**Solutions**:
- Increase health check intervals
- Add explicit waits in tests
- Check Docker resource limits

#### 4. Coverage Below Threshold

**Symptom**: Coverage gate fails

**Solutions**:
- Add missing tests
- Remove dead code
- Adjust threshold if appropriate

#### 5. Performance Regression False Positives

**Symptom**: Performance gate fails on valid changes

**Solutions**:
- Review baseline benchmarks
- Adjust regression threshold
- Add performance annotations

### Debug Mode

Enable debug logging in workflows:

```yaml
- name: Run tests
  env:
    PYTEST_DEBUG: 1
    LOG_LEVEL: DEBUG
  run: pytest -vv --log-cli-level=DEBUG
```

### Local Testing

Test workflows locally using `act`:

```bash
# Install act
brew install act  # macOS
# or
curl https://raw.githubusercontent.com/nektos/act/master/install.sh | sudo bash

# Run workflow locally
act -j nightly-tests

# Run with secrets
act -j nightly-tests --secret-file .secrets
```

---

## Best Practices

### 1. Test Organization

- Keep tests fast (<5 minutes for unit tests)
- Use markers: `@pytest.mark.unit`, `@pytest.mark.integration`
- Separate slow tests from fast tests

### 2. Test Data

- Use fixtures for common test data
- Generate realistic test data
- Don't commit sensitive data

### 3. CI/CD Optimization

- Cache dependencies
- Run tests in parallel
- Use matrix builds for multiple versions

### 4. Monitoring

- Track test execution time
- Monitor flaky test trends
- Review coverage trends

### 5. Maintenance

- Update dependencies regularly
- Review and fix flaky tests promptly
- Keep documentation up to date

---

## Metrics and KPIs

### Test Metrics

- **Test Count**: Total number of tests
- **Test Duration**: Time to run all tests
- **Test Success Rate**: Percentage of passing tests
- **Flaky Test Rate**: Percentage of flaky tests

### Coverage Metrics

- **Line Coverage**: Percentage of lines executed
- **Branch Coverage**: Percentage of branches executed
- **Function Coverage**: Percentage of functions tested

### Performance Metrics

- **Response Time**: P50, P95, P99 latencies
- **Throughput**: Requests per second
- **Error Rate**: Percentage of failed requests

### Quality Metrics

- **Code Complexity**: Average cyclomatic complexity
- **Maintainability Index**: Code maintainability score
- **Security Issues**: Number of vulnerabilities

---

## References

- [GitHub Actions Documentation](https://docs.github.com/en/actions)
- [Pytest Documentation](https://docs.pytest.org/)
- [Hypothesis Documentation](https://hypothesis.readthedocs.io/)
- [Codecov Documentation](https://docs.codecov.com/)
- [Slack Incoming Webhooks](https://api.slack.com/messaging/webhooks)

---

## Support

For issues or questions:
1. Check this documentation
2. Review GitHub Actions logs
3. Check test output and error messages
4. Contact the development team

---

**Last Updated**: 2024-01-15
**Version**: 1.0.0

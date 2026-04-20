# Automated Testing - Quick Reference

## 🚀 Quick Start

### Run Tests Locally

```bash
# All tests
pytest tests/ -v

# Unit tests only
pytest tests/ -v -m "not integration and not e2e"

# With coverage
pytest tests/ -v --cov=app --cov-report=html

# Property-based tests
pytest tests/test_property_based_*.py -v --hypothesis-show-statistics
```

### Generate Test Data

```bash
python scripts/generate_test_data.py --urls 200 --emails 100 --sms 50
```

### Manage Test Environment

```bash
# Setup
python scripts/test_environment_manager.py setup --env local

# Teardown
python scripts/test_environment_manager.py teardown --env local
```

---

## 📅 Scheduled Tests

| Schedule | Type | Duration | Scope |
|----------|------|----------|-------|
| Daily 2 AM UTC | Nightly | ~45 min | Comprehensive suite |
| Sunday 3 AM UTC | Weekly | ~90 min | Full suite + benchmarks |

**Manual Trigger**:
```bash
gh workflow run scheduled-tests.yml -f test_type=nightly
```

---

## 🚪 Deployment Gates

| Gate | Threshold | Tool |
|------|-----------|------|
| Quality | Complexity ≤10, Maintainability ≥65 | Radon |
| Coverage | ≥90% | pytest-cov |
| Performance | <100ms response time | pytest-benchmark |
| Security | 0 critical issues | Safety, Bandit |

**Triggers**: PRs and pushes to `main`/`production`

---

## 📊 Performance Regression

**Threshold**: >10% slower = warning, >50% = failure

**Tracked Metrics**:
- Mean response time
- P95/P99 latency
- Memory usage
- Throughput

**Dashboard**: `https://<username>.github.io/<repo>/dev/bench/`

---

## 🔍 Flaky Test Detection

**Method**: Run tests 5 times, identify inconsistent results

**Output**: GitHub issue with flaky test list

**Labels**: `flaky-test`, `testing`, `bug`

---

## 🔔 Notifications

### Slack
Set webhook URL:
```bash
gh secret set SLACK_WEBHOOK_URL --body "https://hooks.slack.com/..."
```

### GitHub
- PR comments (deployment gates, performance)
- Issues (flaky tests)
- Action summaries

---

## 🔧 Configuration

### Required Secrets

```bash
SLACK_WEBHOOK_URL          # Slack notifications
GEMINI_API_KEY_TEST        # API testing
CODECOV_TOKEN              # Coverage reporting (optional)
```

### Environment Variables

```yaml
PYTHON_VERSION: '3.11'
NODE_VERSION: '18'
MIN_COVERAGE: 90
MAX_RESPONSE_TIME_MS: 100
```

---

## 🐛 Troubleshooting

| Issue | Solution |
|-------|----------|
| Tests timeout | Increase `timeout-minutes` or optimize tests |
| Flaky tests | Add `@pytest.mark.flaky(reruns=3)` |
| Service health fails | Increase health check intervals |
| Coverage below threshold | Add tests or adjust threshold |
| Performance regression | Review baseline or adjust threshold |

### Debug Mode

```bash
pytest -vv --log-cli-level=DEBUG
```

### Local Workflow Testing

```bash
# Install act
brew install act

# Run workflow
act -j nightly-tests --secret-file .secrets
```

---

## 📈 Key Metrics

### Test Metrics
- Test count, duration, success rate
- Flaky test rate

### Coverage Metrics
- Line, branch, function coverage

### Performance Metrics
- Response time (P50, P95, P99)
- Throughput, error rate

### Quality Metrics
- Code complexity
- Maintainability index
- Security issues

---

## 📚 Documentation

- **[Complete Guide](AUTOMATED_TESTING_GUIDE.md)**: Detailed documentation
- **[CI Pipeline](../.github/workflows/README.md)**: Main CI/CD pipeline
- **[GitHub Actions](https://docs.github.com/en/actions)**: Official docs

---

## 🎯 Best Practices

1. ✅ Keep tests fast (<5 min for unit tests)
2. ✅ Use test markers (`@pytest.mark.unit`)
3. ✅ Generate realistic test data
4. ✅ Cache dependencies in CI
5. ✅ Monitor flaky test trends
6. ✅ Review coverage regularly
7. ✅ Fix flaky tests promptly
8. ✅ Update docs with changes

---

## 🆘 Support

1. Check [Automated Testing Guide](AUTOMATED_TESTING_GUIDE.md)
2. Review GitHub Actions logs
3. Check test output
4. Contact development team

---

**Version**: 1.0.0 | **Last Updated**: 2024-01-15

# CI/CD Status Badges

Add these badges to your README.md to display CI/CD status:

## GitHub Actions CI Status

```markdown
![CI Pipeline](https://github.com/YOUR_USERNAME/YOUR_REPO/workflows/Phishing%20Detection%20System%20CI/badge.svg)
```

## Codecov Coverage

```markdown
[![codecov](https://codecov.io/gh/YOUR_USERNAME/YOUR_REPO/branch/main/graph/badge.svg)](https://codecov.io/gh/YOUR_USERNAME/YOUR_REPO)
```

## Individual Job Badges

### Linting
```markdown
![Lint Status](https://github.com/YOUR_USERNAME/YOUR_REPO/workflows/Phishing%20Detection%20System%20CI/badge.svg?event=push&job=lint)
```

### Unit Tests
```markdown
![Unit Tests](https://github.com/YOUR_USERNAME/YOUR_REPO/workflows/Phishing%20Detection%20System%20CI/badge.svg?event=push&job=unit-tests-backend)
```

### Integration Tests
```markdown
![Integration Tests](https://github.com/YOUR_USERNAME/YOUR_REPO/workflows/Phishing%20Detection%20System%20CI/badge.svg?event=push&job=integration-tests)
```

### Property-Based Tests
```markdown
![Property Tests](https://github.com/YOUR_USERNAME/YOUR_REPO/workflows/Phishing%20Detection%20System%20CI/badge.svg?event=push&job=property-tests)
```

### E2E Tests
```markdown
![E2E Tests](https://github.com/YOUR_USERNAME/YOUR_REPO/workflows/Phishing%20Detection%20System%20CI/badge.svg?event=push&job=e2e-extension)
```

### Security Scan
```markdown
![Security Scan](https://github.com/YOUR_USERNAME/YOUR_REPO/workflows/Phishing%20Detection%20System%20CI/badge.svg?event=push&job=security-scan)
```

## Complete Badge Section for README

```markdown
# Phishing Detection System

[![CI Pipeline](https://github.com/YOUR_USERNAME/YOUR_REPO/workflows/Phishing%20Detection%20System%20CI/badge.svg)](https://github.com/YOUR_USERNAME/YOUR_REPO/actions)
[![codecov](https://codecov.io/gh/YOUR_USERNAME/YOUR_REPO/branch/main/graph/badge.svg)](https://codecov.io/gh/YOUR_USERNAME/YOUR_REPO)
[![Python 3.11](https://img.shields.io/badge/python-3.11-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Real-time AI/ML-based phishing detection and prevention system with comprehensive testing and CI/CD pipeline.

## Build Status

| Stage | Status |
|-------|--------|
| Linting | ![Lint](https://github.com/YOUR_USERNAME/YOUR_REPO/workflows/Phishing%20Detection%20System%20CI/badge.svg?job=lint) |
| Unit Tests | ![Unit Tests](https://github.com/YOUR_USERNAME/YOUR_REPO/workflows/Phishing%20Detection%20System%20CI/badge.svg?job=unit-tests-backend) |
| Integration Tests | ![Integration](https://github.com/YOUR_USERNAME/YOUR_REPO/workflows/Phishing%20Detection%20System%20CI/badge.svg?job=integration-tests) |
| Property Tests | ![Property](https://github.com/YOUR_USERNAME/YOUR_REPO/workflows/Phishing%20Detection%20System%20CI/badge.svg?job=property-tests) |
| E2E Tests | ![E2E](https://github.com/YOUR_USERNAME/YOUR_REPO/workflows/Phishing%20Detection%20System%20CI/badge.svg?job=e2e-extension) |
| Security Scan | ![Security](https://github.com/YOUR_USERNAME/YOUR_REPO/workflows/Phishing%20Detection%20System%20CI/badge.svg?job=security-scan) |

## Code Coverage

[![Coverage Graph](https://codecov.io/gh/YOUR_USERNAME/YOUR_REPO/branch/main/graphs/sunburst.svg)](https://codecov.io/gh/YOUR_USERNAME/YOUR_REPO)

### Coverage by Component

| Component | Coverage |
|-----------|----------|
| Detection Engines | ![Coverage](https://codecov.io/gh/YOUR_USERNAME/YOUR_REPO/branch/main/graph/badge.svg?flag=backend-unit) |
| API Endpoints | ![Coverage](https://codecov.io/gh/YOUR_USERNAME/YOUR_REPO/branch/main/graph/badge.svg?flag=backend-integration) |
| Browser Extension | ![Coverage](https://codecov.io/gh/YOUR_USERNAME/YOUR_REPO/branch/main/graph/badge.svg?flag=extension) |
```

## Custom Shields.io Badges

### Test Count
```markdown
![Tests](https://img.shields.io/badge/tests-60+-brightgreen)
```

### Coverage Percentage
```markdown
![Coverage](https://img.shields.io/badge/coverage-90%25-brightgreen)
```

### Build Time
```markdown
![Build Time](https://img.shields.io/badge/build%20time-15min-blue)
```

### Last Updated
```markdown
![Last Updated](https://img.shields.io/github/last-commit/YOUR_USERNAME/YOUR_REPO)
```

## Dynamic Badges (Update Automatically)

### Latest Release
```markdown
![Release](https://img.shields.io/github/v/release/YOUR_USERNAME/YOUR_REPO)
```

### Issues
```markdown
![Issues](https://img.shields.io/github/issues/YOUR_USERNAME/YOUR_REPO)
```

### Pull Requests
```markdown
![PRs](https://img.shields.io/github/issues-pr/YOUR_USERNAME/YOUR_REPO)
```

### Contributors
```markdown
![Contributors](https://img.shields.io/github/contributors/YOUR_USERNAME/YOUR_REPO)
```

## Setup Instructions

1. Replace `YOUR_USERNAME` with your GitHub username
2. Replace `YOUR_REPO` with your repository name
3. Set up Codecov integration:
   - Sign up at https://codecov.io
   - Add your repository
   - Add `CODECOV_TOKEN` to GitHub secrets
4. Add badges to your README.md

## Badge Colors

- ![Green](https://img.shields.io/badge/status-passing-brightgreen) - Tests passing
- ![Red](https://img.shields.io/badge/status-failing-red) - Tests failing
- ![Yellow](https://img.shields.io/badge/status-pending-yellow) - Tests running
- ![Blue](https://img.shields.io/badge/info-documentation-blue) - Information

## Notes

- Badges update automatically on each CI run
- Coverage badges update after Codecov processes reports
- Custom badges can be created at https://shields.io

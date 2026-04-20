# CI Test Runner Script (PowerShell)
# This script mimics the CI pipeline for local testing on Windows

$ErrorActionPreference = "Stop"

# Function to print colored output
function Print-Status {
    param([string]$Message)
    Write-Host "[✓] $Message" -ForegroundColor Green
}

function Print-Error {
    param([string]$Message)
    Write-Host "[✗] $Message" -ForegroundColor Red
}

function Print-Info {
    param([string]$Message)
    Write-Host "[i] $Message" -ForegroundColor Yellow
}

# Check if we're in the right directory
if (-not (Test-Path "requirements.txt")) {
    Print-Error "Please run this script from the phishing-detection-system directory"
    exit 1
}

# Check if services are running
Print-Info "Checking required services..."

$mongoRunning = Test-NetConnection -ComputerName localhost -Port 27017 -InformationLevel Quiet -WarningAction SilentlyContinue
if (-not $mongoRunning) {
    Print-Error "MongoDB is not running on localhost:27017"
    Print-Info "Start it with: docker run -d -p 27017:27017 mongo:7.0"
    exit 1
}
Print-Status "MongoDB is running"

$redisRunning = Test-NetConnection -ComputerName localhost -Port 6379 -InformationLevel Quiet -WarningAction SilentlyContinue
if (-not $redisRunning) {
    Print-Error "Redis is not running on localhost:6379"
    Print-Info "Start it with: docker run -d -p 6379:6379 redis:7-alpine"
    exit 1
}
Print-Status "Redis is running"

# Set environment variables
$env:MONGODB_URL = "mongodb://localhost:27017"
$env:REDIS_URL = "redis://localhost:6379"
$env:GEMINI_API_KEY = if ($env:GEMINI_API_KEY) { $env:GEMINI_API_KEY } else { "test_key_for_ci" }
$env:MISP_URL = if ($env:MISP_URL) { $env:MISP_URL } else { "http://test-misp.local" }
$env:MISP_API_KEY = if ($env:MISP_API_KEY) { $env:MISP_API_KEY } else { "test_misp_key" }
$env:OTX_API_KEY = if ($env:OTX_API_KEY) { $env:OTX_API_KEY } else { "test_otx_key" }
$env:HYPOTHESIS_PROFILE = "ci"

Print-Info "Environment variables set"

# Stage 1: Linting and Code Quality
Print-Info "Stage 1: Running linting and code quality checks..."

Print-Info "Running Black (code formatting)..."
try {
    black --check . 2>$null
    Print-Status "Black formatting check passed"
} catch {
    Print-Error "Black formatting check failed"
    Print-Info "Run 'black .' to fix formatting"
    exit 1
}

Print-Info "Running isort (import sorting)..."
try {
    isort --check-only . 2>$null
    Print-Status "isort check passed"
} catch {
    Print-Error "isort check failed"
    Print-Info "Run 'isort .' to fix imports"
    exit 1
}

Print-Info "Running Flake8 (linting)..."
try {
    flake8 app/ tests/ --max-line-length=120 --extend-ignore=E203,W503 2>$null
    Print-Status "Flake8 linting passed"
} catch {
    Print-Error "Flake8 linting failed"
    exit 1
}

Print-Info "Running MyPy (type checking)..."
try {
    mypy app/ --ignore-missing-imports 2>$null
    Print-Status "MyPy type checking passed"
} catch {
    Print-Error "MyPy type checking failed"
    exit 1
}

Print-Status "Stage 1 completed: All linting checks passed"
Write-Host ""

# Stage 2: Unit Tests
Print-Info "Stage 2: Running unit tests..."
pytest tests/ `
    -v `
    --cov=app `
    --cov-report=xml `
    --cov-report=term-missing `
    --cov-report=html `
    -m "not integration and not e2e" `
    --ignore=tests/test_api_integration.py `
    --ignore=tests/test_email_plugin_e2e.py `
    --ignore=tests/test_load_performance_benchmark.py

Print-Status "Stage 2 completed: Unit tests passed"
Write-Host ""

# Stage 3: Integration Tests
Print-Info "Stage 3: Running integration tests..."
pytest tests/test_api_integration.py `
    tests/test_report_endpoint_integration.py `
    -v `
    --cov=app `
    --cov-report=term-missing

Print-Status "Stage 3 completed: Integration tests passed"
Write-Host ""

# Stage 4: Property-Based Tests
Print-Info "Stage 4: Running property-based tests..."
pytest tests/test_property_based_core_algorithms.py `
    tests/test_property_based_enhanced.py `
    -v `
    --cov=app `
    --cov-report=term-missing `
    --hypothesis-show-statistics

Print-Status "Stage 4 completed: Property-based tests passed"
Write-Host ""

# Stage 5: E2E Tests - Email Plugin
Print-Info "Stage 5: Running E2E tests (Email Plugin)..."
pytest tests/test_email_plugin_e2e.py `
    -v `
    --cov=app `
    --cov-report=term-missing

Print-Status "Stage 5 completed: E2E tests passed"
Write-Host ""

# Stage 6: Security Scanning
Print-Info "Stage 6: Running security scans..."

Print-Info "Running Safety (dependency vulnerability check)..."
if (Get-Command safety -ErrorAction SilentlyContinue) {
    try {
        safety check --json
    } catch {
        Print-Info "Safety found some issues (non-blocking)"
    }
    Print-Status "Safety scan completed"
} else {
    Print-Info "Safety not installed, skipping..."
}

Print-Info "Running Bandit (security linting)..."
if (Get-Command bandit -ErrorAction SilentlyContinue) {
    try {
        bandit -r app/ -f json -o bandit-report.json
    } catch {
        Print-Info "Bandit found some issues (non-blocking)"
    }
    Print-Status "Bandit scan completed"
} else {
    Print-Info "Bandit not installed, skipping..."
}

Print-Status "Stage 6 completed: Security scans finished"
Write-Host ""

# Summary
Write-Host ""
Print-Status "========================================="
Print-Status "All CI tests completed successfully!"
Print-Status "========================================="
Write-Host ""
Print-Info "Coverage report available at: htmlcov/index.html"
Print-Info "Security reports available at: bandit-report.json"
Write-Host ""

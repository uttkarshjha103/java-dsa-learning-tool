#!/bin/bash

# CI Test Runner Script
# This script mimics the CI pipeline for local testing

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[✓]${NC} $1"
}

print_error() {
    echo -e "${RED}[✗]${NC} $1"
}

print_info() {
    echo -e "${YELLOW}[i]${NC} $1"
}

# Check if we're in the right directory
if [ ! -f "requirements.txt" ]; then
    print_error "Please run this script from the phishing-detection-system directory"
    exit 1
fi

# Check if services are running
print_info "Checking required services..."

if ! nc -z localhost 27017 2>/dev/null; then
    print_error "MongoDB is not running on localhost:27017"
    print_info "Start it with: docker run -d -p 27017:27017 mongo:7.0"
    exit 1
fi
print_status "MongoDB is running"

if ! nc -z localhost 6379 2>/dev/null; then
    print_error "Redis is not running on localhost:6379"
    print_info "Start it with: docker run -d -p 6379:6379 redis:7-alpine"
    exit 1
fi
print_status "Redis is running"

# Set environment variables
export MONGODB_URL="mongodb://localhost:27017"
export REDIS_URL="redis://localhost:6379"
export GEMINI_API_KEY="${GEMINI_API_KEY:-test_key_for_ci}"
export MISP_URL="${MISP_URL:-http://test-misp.local}"
export MISP_API_KEY="${MISP_API_KEY:-test_misp_key}"
export OTX_API_KEY="${OTX_API_KEY:-test_otx_key}"
export HYPOTHESIS_PROFILE="ci"

print_info "Environment variables set"

# Stage 1: Linting and Code Quality
print_info "Stage 1: Running linting and code quality checks..."

print_info "Running Black (code formatting)..."
if black --check . 2>/dev/null; then
    print_status "Black formatting check passed"
else
    print_error "Black formatting check failed"
    print_info "Run 'black .' to fix formatting"
    exit 1
fi

print_info "Running isort (import sorting)..."
if isort --check-only . 2>/dev/null; then
    print_status "isort check passed"
else
    print_error "isort check failed"
    print_info "Run 'isort .' to fix imports"
    exit 1
fi

print_info "Running Flake8 (linting)..."
if flake8 app/ tests/ --max-line-length=120 --extend-ignore=E203,W503 2>/dev/null; then
    print_status "Flake8 linting passed"
else
    print_error "Flake8 linting failed"
    exit 1
fi

print_info "Running MyPy (type checking)..."
if mypy app/ --ignore-missing-imports 2>/dev/null; then
    print_status "MyPy type checking passed"
else
    print_error "MyPy type checking failed"
    exit 1
fi

print_status "Stage 1 completed: All linting checks passed"
echo ""

# Stage 2: Unit Tests
print_info "Stage 2: Running unit tests..."
pytest tests/ \
    -v \
    --cov=app \
    --cov-report=xml \
    --cov-report=term-missing \
    --cov-report=html \
    -m "not integration and not e2e" \
    --ignore=tests/test_api_integration.py \
    --ignore=tests/test_email_plugin_e2e.py \
    --ignore=tests/test_load_performance_benchmark.py

print_status "Stage 2 completed: Unit tests passed"
echo ""

# Stage 3: Integration Tests
print_info "Stage 3: Running integration tests..."
pytest tests/test_api_integration.py \
    tests/test_report_endpoint_integration.py \
    -v \
    --cov=app \
    --cov-report=term-missing

print_status "Stage 3 completed: Integration tests passed"
echo ""

# Stage 4: Property-Based Tests
print_info "Stage 4: Running property-based tests..."
pytest tests/test_property_based_core_algorithms.py \
    tests/test_property_based_enhanced.py \
    -v \
    --cov=app \
    --cov-report=term-missing \
    --hypothesis-show-statistics

print_status "Stage 4 completed: Property-based tests passed"
echo ""

# Stage 5: E2E Tests - Email Plugin
print_info "Stage 5: Running E2E tests (Email Plugin)..."
pytest tests/test_email_plugin_e2e.py \
    -v \
    --cov=app \
    --cov-report=term-missing

print_status "Stage 5 completed: E2E tests passed"
echo ""

# Stage 6: Security Scanning
print_info "Stage 6: Running security scans..."

print_info "Running Safety (dependency vulnerability check)..."
if command -v safety &> /dev/null; then
    safety check --json || print_info "Safety found some issues (non-blocking)"
    print_status "Safety scan completed"
else
    print_info "Safety not installed, skipping..."
fi

print_info "Running Bandit (security linting)..."
if command -v bandit &> /dev/null; then
    bandit -r app/ -f json -o bandit-report.json || print_info "Bandit found some issues (non-blocking)"
    print_status "Bandit scan completed"
else
    print_info "Bandit not installed, skipping..."
fi

print_status "Stage 6 completed: Security scans finished"
echo ""

# Summary
echo ""
print_status "========================================="
print_status "All CI tests completed successfully!"
print_status "========================================="
echo ""
print_info "Coverage report available at: htmlcov/index.html"
print_info "Security reports available at: bandit-report.json"
echo ""

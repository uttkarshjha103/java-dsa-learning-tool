#!/bin/bash

# Build and Push Docker Images Script
# Usage: ./scripts/build-and-push.sh [registry] [version]

set -e

# Configuration
REGISTRY=${1:-"docker.io"}
VERSION=${2:-"latest"}
PROJECT_NAME="phishing-detection"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    log_error "Docker is not running. Please start Docker and try again."
    exit 1
fi

log_info "Building Docker images for ${PROJECT_NAME}..."
log_info "Registry: ${REGISTRY}"
log_info "Version: ${VERSION}"

# Build API image
log_info "Building API image..."
docker build \
    -t ${REGISTRY}/${PROJECT_NAME}-api:${VERSION} \
    -t ${REGISTRY}/${PROJECT_NAME}-api:latest \
    -f Dockerfile.prod \
    .

if [ $? -eq 0 ]; then
    log_info "API image built successfully"
else
    log_error "Failed to build API image"
    exit 1
fi

# Get image size
IMAGE_SIZE=$(docker images ${REGISTRY}/${PROJECT_NAME}-api:${VERSION} --format "{{.Size}}")
log_info "API image size: ${IMAGE_SIZE}"

# Security scan (optional)
if command -v trivy &> /dev/null; then
    log_info "Running security scan with Trivy..."
    trivy image ${REGISTRY}/${PROJECT_NAME}-api:${VERSION}
else
    log_warn "Trivy not found. Skipping security scan."
fi

# Tag images
log_info "Tagging images..."
docker tag ${REGISTRY}/${PROJECT_NAME}-api:${VERSION} ${REGISTRY}/${PROJECT_NAME}-api:latest

# Push to registry
read -p "Push images to registry? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    log_info "Logging in to registry..."
    docker login ${REGISTRY}
    
    log_info "Pushing API image (version ${VERSION})..."
    docker push ${REGISTRY}/${PROJECT_NAME}-api:${VERSION}
    
    log_info "Pushing API image (latest)..."
    docker push ${REGISTRY}/${PROJECT_NAME}-api:latest
    
    log_info "Images pushed successfully!"
else
    log_info "Skipping push to registry"
fi

# Summary
log_info "Build completed successfully!"
log_info "Images:"
log_info "  - ${REGISTRY}/${PROJECT_NAME}-api:${VERSION}"
log_info "  - ${REGISTRY}/${PROJECT_NAME}-api:latest"

# Show images
docker images | grep ${PROJECT_NAME}

log_info "Done!"

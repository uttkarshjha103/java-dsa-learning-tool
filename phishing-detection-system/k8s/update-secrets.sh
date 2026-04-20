#!/bin/bash

# Script to securely update Kubernetes secrets
# This script helps generate and update secrets without exposing them in files

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

NAMESPACE="phishing-detection"

print_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Kubernetes Secrets Configuration${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""

# Function to generate random password
generate_password() {
    openssl rand -base64 32 | tr -d "=+/" | cut -c1-32
}

# Function to read secret input
read_secret() {
    local prompt="$1"
    local var_name="$2"
    local default="$3"
    
    if [ -n "$default" ]; then
        read -sp "$prompt [$default]: " value
    else
        read -sp "$prompt: " value
    fi
    echo
    
    if [ -z "$value" ] && [ -n "$default" ]; then
        value="$default"
    fi
    
    eval "$var_name='$value'"
}

print_info "This script will help you configure secrets for the Phishing Detection System"
echo ""

# Generate or input secrets
print_warning "Press Enter to auto-generate passwords, or type your own"
echo ""

# API Secrets
echo -e "${YELLOW}API Secrets:${NC}"
read_secret "Enter SECRET_KEY (or press Enter to generate)" SECRET_KEY "$(generate_password)"
read_secret "Enter GEMINI_API_KEY" GEMINI_API_KEY ""
read_secret "Enter MISP_API_KEY" MISP_API_KEY ""
read -p "Enter MISP_URL: " MISP_URL
read_secret "Enter OTX_API_KEY" OTX_API_KEY ""
echo ""

# MongoDB Secrets
echo -e "${YELLOW}MongoDB Secrets:${NC}"
MONGODB_ROOT_USERNAME="admin"
read_secret "Enter MongoDB root password (or press Enter to generate)" MONGODB_ROOT_PASSWORD "$(generate_password)"
MONGODB_USERNAME="phishing_user"
read_secret "Enter MongoDB user password (or press Enter to generate)" MONGODB_PASSWORD "$(generate_password)"
echo ""

# Redis Secrets
echo -e "${YELLOW}Redis Secrets:${NC}"
read_secret "Enter Redis password (or press Enter to generate)" REDIS_PASSWORD "$(generate_password)"
echo ""

# Validate required fields
if [ -z "$GEMINI_API_KEY" ]; then
    print_error "GEMINI_API_KEY is required!"
    exit 1
fi

# Create namespace if it doesn't exist
kubectl create namespace $NAMESPACE --dry-run=client -o yaml | kubectl apply -f -

# Create API secrets
print_info "Creating API secrets..."
kubectl create secret generic phishing-api-secrets \
    --from-literal=SECRET_KEY="$SECRET_KEY" \
    --from-literal=GEMINI_API_KEY="$GEMINI_API_KEY" \
    --from-literal=MISP_API_KEY="$MISP_API_KEY" \
    --from-literal=MISP_URL="$MISP_URL" \
    --from-literal=OTX_API_KEY="$OTX_API_KEY" \
    -n $NAMESPACE \
    --dry-run=client -o yaml | kubectl apply -f -

# Create MongoDB secrets
print_info "Creating MongoDB secrets..."
kubectl create secret generic mongodb-secrets \
    --from-literal=MONGODB_ROOT_USERNAME="$MONGODB_ROOT_USERNAME" \
    --from-literal=MONGODB_ROOT_PASSWORD="$MONGODB_ROOT_PASSWORD" \
    --from-literal=MONGODB_USERNAME="$MONGODB_USERNAME" \
    --from-literal=MONGODB_PASSWORD="$MONGODB_PASSWORD" \
    -n $NAMESPACE \
    --dry-run=client -o yaml | kubectl apply -f -

# Create Redis secrets
print_info "Creating Redis secrets..."
kubectl create secret generic redis-secrets \
    --from-literal=REDIS_PASSWORD="$REDIS_PASSWORD" \
    -n $NAMESPACE \
    --dry-run=client -o yaml | kubectl apply -f -

echo ""
print_info "Secrets created successfully!"
echo ""

# Save credentials to a secure file (optional)
read -p "Save credentials to a secure file? (yes/no): " -r
echo

if [[ $REPLY =~ ^[Yy][Ee][Ss]$ ]]; then
    CREDS_FILE="credentials-$(date +%Y%m%d-%H%M%S).txt"
    cat > "$CREDS_FILE" << EOF
# Phishing Detection System Credentials
# Generated: $(date)
# KEEP THIS FILE SECURE AND DO NOT COMMIT TO VERSION CONTROL

API Secrets:
-----------
SECRET_KEY: $SECRET_KEY
GEMINI_API_KEY: $GEMINI_API_KEY
MISP_API_KEY: $MISP_API_KEY
MISP_URL: $MISP_URL
OTX_API_KEY: $OTX_API_KEY

MongoDB Secrets:
---------------
MONGODB_ROOT_USERNAME: $MONGODB_ROOT_USERNAME
MONGODB_ROOT_PASSWORD: $MONGODB_ROOT_PASSWORD
MONGODB_USERNAME: $MONGODB_USERNAME
MONGODB_PASSWORD: $MONGODB_PASSWORD

Redis Secrets:
-------------
REDIS_PASSWORD: $REDIS_PASSWORD
EOF
    
    chmod 600 "$CREDS_FILE"
    print_info "Credentials saved to: $CREDS_FILE"
    print_warning "Keep this file secure and delete it after backing up to a secure location!"
fi

echo ""
print_info "You can now proceed with deployment using: ./deploy.sh"

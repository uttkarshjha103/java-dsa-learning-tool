#!/bin/bash

# Database Restore Script
# Usage: ./scripts/restore.sh [backup-file]

set -e

# Configuration
MONGODB_CONTAINER="phishing-mongodb"
REDIS_CONTAINER="phishing-redis"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if backup file is provided
if [ -z "$1" ]; then
    log_error "Usage: ./scripts/restore.sh [backup-file]"
    log_info "Available backups:"
    ls -lh ./backups/*.tar.gz 2>/dev/null || echo "No backups found"
    exit 1
fi

BACKUP_FILE=$1

# Check if backup file exists
if [ ! -f "${BACKUP_FILE}" ]; then
    log_error "Backup file not found: ${BACKUP_FILE}"
    exit 1
fi

log_warn "WARNING: This will overwrite existing data!"
read -p "Are you sure you want to restore from ${BACKUP_FILE}? (yes/no) " -r
if [[ ! $REPLY =~ ^[Yy][Ee][Ss]$ ]]; then
    log_info "Restore cancelled"
    exit 0
fi

# Check if containers are running
if ! docker ps | grep -q ${MONGODB_CONTAINER}; then
    log_error "MongoDB container is not running"
    exit 1
fi

# Extract backup
log_info "Extracting backup archive..."
TEMP_DIR=$(mktemp -d)
tar -xzf ${BACKUP_FILE} -C ${TEMP_DIR}

# Restore MongoDB
MONGODB_BACKUP=$(find ${TEMP_DIR} -name "mongodb-*.archive" | head -1)
if [ -f "${MONGODB_BACKUP}" ]; then
    log_info "Restoring MongoDB..."
    
    docker exec -i ${MONGODB_CONTAINER} mongorestore \
        --username admin \
        --password password \
        --authenticationDatabase admin \
        --drop \
        --archive < ${MONGODB_BACKUP}
    
    if [ $? -eq 0 ]; then
        log_info "MongoDB restore completed successfully"
    else
        log_error "MongoDB restore failed"
        rm -rf ${TEMP_DIR}
        exit 1
    fi
else
    log_warn "MongoDB backup not found in archive"
fi

# Restore Redis
REDIS_BACKUP=$(find ${TEMP_DIR} -name "redis-*.rdb" | head -1)
if [ -f "${REDIS_BACKUP}" ]; then
    log_info "Restoring Redis..."
    
    # Stop Redis to restore RDB file
    docker-compose stop redis
    
    # Copy RDB file
    docker cp ${REDIS_BACKUP} ${REDIS_CONTAINER}:/data/dump.rdb
    
    # Start Redis
    docker-compose start redis
    
    # Wait for Redis to start
    sleep 5
    
    if docker exec ${REDIS_CONTAINER} redis-cli ping > /dev/null 2>&1; then
        log_info "Redis restore completed successfully"
    else
        log_error "Redis restore failed"
    fi
else
    log_warn "Redis backup not found in archive"
fi

# Cleanup
rm -rf ${TEMP_DIR}

log_info "Restore completed!"
log_info "Please verify the data integrity"

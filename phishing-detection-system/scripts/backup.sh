#!/bin/bash

# Database Backup Script
# Usage: ./scripts/backup.sh [backup-dir]

set -e

# Configuration
BACKUP_DIR=${1:-"./backups"}
TIMESTAMP=$(date +%Y%m%d-%H%M%S)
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

# Create backup directory
mkdir -p ${BACKUP_DIR}

log_info "Starting backup process..."
log_info "Backup directory: ${BACKUP_DIR}"
log_info "Timestamp: ${TIMESTAMP}"

# Check if containers are running
if ! docker ps | grep -q ${MONGODB_CONTAINER}; then
    log_error "MongoDB container is not running"
    exit 1
fi

if ! docker ps | grep -q ${REDIS_CONTAINER}; then
    log_warn "Redis container is not running"
fi

# Backup MongoDB
log_info "Backing up MongoDB..."
MONGODB_BACKUP="${BACKUP_DIR}/mongodb-${TIMESTAMP}.archive"

docker exec ${MONGODB_CONTAINER} mongodump \
    --username admin \
    --password password \
    --authenticationDatabase admin \
    --archive > ${MONGODB_BACKUP}

if [ $? -eq 0 ]; then
    MONGODB_SIZE=$(du -h ${MONGODB_BACKUP} | cut -f1)
    log_info "MongoDB backup completed: ${MONGODB_BACKUP} (${MONGODB_SIZE})"
else
    log_error "MongoDB backup failed"
    exit 1
fi

# Backup Redis
log_info "Backing up Redis..."
REDIS_BACKUP="${BACKUP_DIR}/redis-${TIMESTAMP}.rdb"

docker exec ${REDIS_CONTAINER} redis-cli SAVE
docker cp ${REDIS_CONTAINER}:/data/dump.rdb ${REDIS_BACKUP}

if [ $? -eq 0 ]; then
    REDIS_SIZE=$(du -h ${REDIS_BACKUP} | cut -f1)
    log_info "Redis backup completed: ${REDIS_BACKUP} (${REDIS_SIZE})"
else
    log_warn "Redis backup failed (non-critical)"
fi

# Compress backups
log_info "Compressing backups..."
ARCHIVE_NAME="${BACKUP_DIR}/phishing-detection-backup-${TIMESTAMP}.tar.gz"

tar -czf ${ARCHIVE_NAME} \
    -C ${BACKUP_DIR} \
    mongodb-${TIMESTAMP}.archive \
    redis-${TIMESTAMP}.rdb 2>/dev/null || true

if [ $? -eq 0 ]; then
    ARCHIVE_SIZE=$(du -h ${ARCHIVE_NAME} | cut -f1)
    log_info "Archive created: ${ARCHIVE_NAME} (${ARCHIVE_SIZE})"
    
    # Remove individual backup files
    rm -f ${MONGODB_BACKUP} ${REDIS_BACKUP}
else
    log_warn "Failed to create archive, keeping individual backup files"
fi

# Cleanup old backups (keep last 7 days)
log_info "Cleaning up old backups (keeping last 7 days)..."
find ${BACKUP_DIR} -name "*.tar.gz" -mtime +7 -delete
find ${BACKUP_DIR} -name "*.archive" -mtime +7 -delete
find ${BACKUP_DIR} -name "*.rdb" -mtime +7 -delete

# Summary
log_info "Backup completed successfully!"
log_info "Backup files:"
ls -lh ${BACKUP_DIR}/*${TIMESTAMP}* 2>/dev/null || ls -lh ${BACKUP_DIR}/ | tail -5

log_info "Done!"

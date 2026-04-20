.PHONY: help build up down restart logs ps clean test shell backup restore

# Default target
help:
	@echo "Phishing Detection System - Docker Commands"
	@echo ""
	@echo "Development:"
	@echo "  make build          - Build all Docker images"
	@echo "  make up             - Start all services"
	@echo "  make down           - Stop all services"
	@echo "  make restart        - Restart all services"
	@echo "  make logs           - View logs (all services)"
	@echo "  make logs-api       - View API logs"
	@echo "  make ps             - Show running containers"
	@echo "  make shell          - Open shell in API container"
	@echo "  make test           - Run tests in container"
	@echo ""
	@echo "Production:"
	@echo "  make build-prod     - Build production images"
	@echo "  make up-prod        - Start production services"
	@echo "  make down-prod      - Stop production services"
	@echo "  make logs-prod      - View production logs"
	@echo ""
	@echo "Maintenance:"
	@echo "  make clean          - Remove containers and volumes"
	@echo "  make clean-all      - Remove everything including images"
	@echo "  make backup         - Backup databases"
	@echo "  make restore        - Restore databases"
	@echo "  make prune          - Clean up Docker system"
	@echo ""
	@echo "Database:"
	@echo "  make mongo-shell    - Open MongoDB shell"
	@echo "  make redis-cli      - Open Redis CLI"
	@echo "  make db-init        - Initialize database"
	@echo ""
	@echo "Extension:"
	@echo "  make build-extension - Build browser extension"

# Development commands
build:
	docker-compose build

up:
	docker-compose up -d

down:
	docker-compose down

restart:
	docker-compose restart

logs:
	docker-compose logs -f

logs-api:
	docker-compose logs -f api

logs-mongodb:
	docker-compose logs -f mongodb

logs-redis:
	docker-compose logs -f redis

ps:
	docker-compose ps

shell:
	docker-compose exec api /bin/bash

shell-root:
	docker-compose exec -u root api /bin/bash

test:
	docker-compose exec api pytest tests/ -v

test-coverage:
	docker-compose exec api pytest tests/ --cov=app --cov-report=html

# Production commands
build-prod:
	docker-compose -f docker-compose.prod.yml build

up-prod:
	docker-compose -f docker-compose.prod.yml up -d

down-prod:
	docker-compose -f docker-compose.prod.yml down

logs-prod:
	docker-compose -f docker-compose.prod.yml logs -f

restart-prod:
	docker-compose -f docker-compose.prod.yml restart

ps-prod:
	docker-compose -f docker-compose.prod.yml ps

# Database commands
mongo-shell:
	docker-compose exec mongodb mongosh -u admin -p password

redis-cli:
	docker-compose exec redis redis-cli

db-init:
	docker-compose exec mongodb mongosh -u admin -p password /docker-entrypoint-initdb.d/mongo-init.js

# Backup and restore
backup:
	@echo "Backing up MongoDB..."
	@mkdir -p backups
	docker-compose exec -T mongodb mongodump \
		--username admin \
		--password password \
		--authenticationDatabase admin \
		--archive > backups/mongodb-backup-$$(date +%Y%m%d-%H%M%S).archive
	@echo "Backup completed: backups/mongodb-backup-$$(date +%Y%m%d-%H%M%S).archive"

restore:
	@echo "Available backups:"
	@ls -lh backups/
	@read -p "Enter backup filename: " backup; \
	docker-compose exec -T mongodb mongorestore \
		--username admin \
		--password password \
		--authenticationDatabase admin \
		--archive < backups/$$backup

# Cleanup commands
clean:
	docker-compose down -v

clean-all:
	docker-compose down -v --rmi all

prune:
	docker system prune -af --volumes

# Extension build
build-extension:
	docker-compose --profile build up extension-builder
	docker cp phishing-extension-builder:/build/dist ./extension-dist
	@echo "Extension built in ./extension-dist"

# Health checks
health:
	@echo "Checking service health..."
	@curl -f http://localhost:8000/api/v1/health || echo "API: UNHEALTHY"
	@docker-compose exec mongodb mongosh --quiet --eval "db.adminCommand('ping')" || echo "MongoDB: UNHEALTHY"
	@docker-compose exec redis redis-cli ping || echo "Redis: UNHEALTHY"

# Stats
stats:
	docker stats --no-stream

# Update images
update:
	docker-compose pull
	docker-compose build --pull

# Development workflow
dev: build up logs

# Production workflow
prod: build-prod up-prod

# Quick restart for development
quick-restart:
	docker-compose restart api
	docker-compose logs -f api

# Run specific test
test-file:
	@read -p "Enter test file path: " testfile; \
	docker-compose exec api pytest $$testfile -v

# Format code
format:
	docker-compose exec api black app/
	docker-compose exec api isort app/

# Lint code
lint:
	docker-compose exec api flake8 app/
	docker-compose exec api mypy app/

# Security scan
security-scan:
	docker scan phishing-detection-system_api

# Export logs
export-logs:
	@mkdir -p logs/export
	docker-compose logs --no-log-prefix > logs/export/all-services-$$(date +%Y%m%d-%H%M%S).log
	@echo "Logs exported to logs/export/"

# Monitor resources
monitor:
	watch -n 2 'docker stats --no-stream'

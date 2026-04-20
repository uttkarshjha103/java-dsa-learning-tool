.PHONY: help deploy verify cleanup secrets dev staging prod status logs shell backup

NAMESPACE := phishing-detection
DEPLOYMENT := phishing-api

help: ## Show this help message
	@echo "Phishing Detection System - Kubernetes Deployment"
	@echo ""
	@echo "Usage: make [target]"
	@echo ""
	@echo "Targets:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

secrets: ## Configure secrets interactively
	@echo "Configuring secrets..."
	@./update-secrets.sh

deploy: ## Deploy all resources to Kubernetes
	@echo "Deploying Phishing Detection System..."
	@./deploy.sh

verify: ## Verify deployment health
	@echo "Verifying deployment..."
	@./verify-deployment.sh

cleanup: ## Remove all resources
	@echo "Cleaning up resources..."
	@./cleanup.sh

dev: ## Deploy development environment
	@echo "Deploying development environment..."
	@kubectl apply -k overlays/development/

staging: ## Deploy staging environment
	@echo "Deploying staging environment..."
	@kubectl apply -k overlays/staging/

prod: ## Deploy production environment
	@echo "Deploying production environment..."
	@kubectl apply -k overlays/production/

status: ## Show deployment status
	@echo "=== Pods ==="
	@kubectl get pods -n $(NAMESPACE)
	@echo ""
	@echo "=== Services ==="
	@kubectl get svc -n $(NAMESPACE)
	@echo ""
	@echo "=== Ingress ==="
	@kubectl get ingress -n $(NAMESPACE)
	@echo ""
	@echo "=== HPA ==="
	@kubectl get hpa -n $(NAMESPACE)

logs: ## View API logs
	@kubectl logs -f deployment/$(DEPLOYMENT) -n $(NAMESPACE)

logs-all: ## View logs from all API pods
	@kubectl logs -f deployment/$(DEPLOYMENT) -n $(NAMESPACE) --all-containers=true

shell: ## Open shell in API pod
	@kubectl exec -it deployment/$(DEPLOYMENT) -n $(NAMESPACE) -- /bin/bash

port-forward: ## Port forward API to localhost:8000
	@echo "Forwarding API to http://localhost:8000"
	@kubectl port-forward svc/phishing-api-service 8000:8000 -n $(NAMESPACE)

test-health: ## Test API health endpoint
	@kubectl exec -it deployment/$(DEPLOYMENT) -n $(NAMESPACE) -- \
		curl -s http://localhost:8000/api/v1/health | jq .

backup: ## Create manual MongoDB backup
	@echo "Creating MongoDB backup..."
	@kubectl create job --from=cronjob/mongodb-backup mongodb-backup-$$(date +%Y%m%d-%H%M%S) -n $(NAMESPACE)

scale: ## Scale API replicas (usage: make scale REPLICAS=5)
	@kubectl scale deployment $(DEPLOYMENT) --replicas=$(REPLICAS) -n $(NAMESPACE)
	@echo "Scaled $(DEPLOYMENT) to $(REPLICAS) replicas"

restart: ## Restart API deployment
	@kubectl rollout restart deployment/$(DEPLOYMENT) -n $(NAMESPACE)
	@echo "Restarting $(DEPLOYMENT)..."

rollback: ## Rollback API to previous version
	@kubectl rollout undo deployment/$(DEPLOYMENT) -n $(NAMESPACE)
	@echo "Rolling back $(DEPLOYMENT)..."

top: ## Show resource usage
	@kubectl top pods -n $(NAMESPACE)

events: ## Show recent events
	@kubectl get events -n $(NAMESPACE) --sort-by='.lastTimestamp' | tail -n 20

describe-api: ## Describe API deployment
	@kubectl describe deployment $(DEPLOYMENT) -n $(NAMESPACE)

describe-mongo: ## Describe MongoDB deployment
	@kubectl describe deployment mongodb -n $(NAMESPACE)

describe-redis: ## Describe Redis deployment
	@kubectl describe deployment redis -n $(NAMESPACE)

get-secrets: ## List secrets (names only)
	@kubectl get secrets -n $(NAMESPACE)

get-configmaps: ## List configmaps
	@kubectl get configmaps -n $(NAMESPACE)

get-pvc: ## Show persistent volume claims
	@kubectl get pvc -n $(NAMESPACE)

watch: ## Watch pod status
	@kubectl get pods -n $(NAMESPACE) -w

clean-failed: ## Delete failed pods
	@kubectl delete pods --field-selector status.phase=Failed -n $(NAMESPACE)

update-image: ## Update API image (usage: make update-image TAG=v2.0.0)
	@kubectl set image deployment/$(DEPLOYMENT) api=phishing-detection-api:$(TAG) -n $(NAMESPACE)
	@kubectl rollout status deployment/$(DEPLOYMENT) -n $(NAMESPACE)

apply-all: ## Apply all manifests
	@kubectl apply -f namespace.yaml
	@kubectl apply -f configmap.yaml
	@kubectl apply -f secrets.yaml
	@kubectl apply -f persistent-volumes.yaml
	@kubectl apply -f mongodb-deployment.yaml
	@kubectl apply -f redis-deployment.yaml
	@kubectl apply -f rbac.yaml
	@kubectl apply -f api-deployment.yaml
	@kubectl apply -f hpa.yaml
	@kubectl apply -f ingress.yaml
	@kubectl apply -f network-policy.yaml
	@kubectl apply -f pod-disruption-budget.yaml
	@kubectl apply -f cronjob-backup.yaml
	@kubectl apply -f service-monitor.yaml

delete-all: ## Delete all manifests
	@kubectl delete -f service-monitor.yaml --ignore-not-found=true
	@kubectl delete -f cronjob-backup.yaml --ignore-not-found=true
	@kubectl delete -f pod-disruption-budget.yaml --ignore-not-found=true
	@kubectl delete -f network-policy.yaml --ignore-not-found=true
	@kubectl delete -f ingress.yaml --ignore-not-found=true
	@kubectl delete -f hpa.yaml --ignore-not-found=true
	@kubectl delete -f api-deployment.yaml --ignore-not-found=true
	@kubectl delete -f rbac.yaml --ignore-not-found=true
	@kubectl delete -f redis-deployment.yaml --ignore-not-found=true
	@kubectl delete -f mongodb-deployment.yaml --ignore-not-found=true
	@kubectl delete -f persistent-volumes.yaml --ignore-not-found=true
	@kubectl delete -f secrets.yaml --ignore-not-found=true
	@kubectl delete -f configmap.yaml --ignore-not-found=true
	@kubectl delete -f namespace.yaml --ignore-not-found=true

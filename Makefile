.PHONY: help setup start stop restart logs clean build deploy test health

# Default target
help:
	@echo "metaMCP - Production-Grade Multi-Agent Platform"
	@echo ""
	@echo "Available commands:"
	@echo "  make setup      - Initial setup (create directories, .env files)"
	@echo "  make start      - Start all services"
	@echo "  make stop       - Stop all services"
	@echo "  make restart    - Restart all services"
	@echo "  make logs       - View logs from all services"
	@echo "  make logs-f     - Follow logs from all services"
	@echo "  make clean      - Clean up containers, volumes, and build cache"
	@echo "  make build      - Build all Docker images"
	@echo "  make deploy     - Deploy to production"
	@echo "  make test       - Run tests"
	@echo "  make health     - Check health of all services"
	@echo "  make ps         - Show running containers"
	@echo "  make down       - Stop and remove all containers"

# Initial setup
setup:
	@echo "Running setup script..."
	@./scripts/setup.sh

# Start all services
start:
	@echo "Starting metaMCP platform..."
	@./scripts/start.sh

# Stop all services
stop:
	@echo "Stopping metaMCP platform..."
	@./scripts/stop.sh

# Restart all services
restart: stop start
	@echo "Services restarted"

# View logs
logs:
	@docker-compose logs

# Follow logs
logs-f:
	@docker-compose logs -f

# Clean up everything
clean:
	@echo "Cleaning up Docker resources..."
	@docker-compose down -v
	@docker system prune -f
	@echo "Cleanup complete"

# Build all images
build:
	@echo "Building all Docker images..."
	@docker-compose build --no-cache

# Deploy to production
deploy:
	@echo "Deploying to production..."
	@./scripts/deploy-production.sh

# Run tests
test:
	@echo "Running tests..."
	@docker-compose config
	@echo "Docker Compose configuration is valid"

# Health check
health:
	@echo "Checking service health..."
	@curl -f http://localhost/health || echo "Services not responding"
	@echo ""

# Show running containers
ps:
	@docker-compose ps

# Stop and remove containers
down:
	@docker-compose down

# Service-specific logs
logs-backend:
	@docker-compose logs production-backend

logs-gateway:
	@docker-compose logs mcp-gateway

logs-nginx:
	@docker-compose logs nginx-proxy

logs-llm:
	@docker-compose logs fullstack-llm

logs-langgraph:
	@docker-compose logs langgraph-backend

# FinSight AI - M4 MacBook Optimized Makefile

.PHONY: help setup install start stop restart status logs test demo benchmark clean build deploy health

# Configuration
PYTHON := python3.11
VENV := .venv
COMPOSE_FILE := docker-compose.yml

# Colors for output
RED := \033[31m
GREEN := \033[32m
YELLOW := \033[33m
BLUE := \033[34m
RESET := \033[0m

# Default target
help:
	@echo "$(BLUE)FinSight AI - Real-Time Fraud Detection System$(RESET)"
	@echo "$(BLUE)Optimized for Apple Silicon M4 MacBook$(RESET)"
	@echo ""
	@echo "$(GREEN)Setup Commands:$(RESET)"
	@echo "  setup         Complete setup for M4 MacBook"
	@echo "  install       Install Python dependencies only"
	@echo ""
	@echo "$(GREEN)Service Management:$(RESET)"
	@echo "  start         Start all services"
	@echo "  stop          Stop all services"
	@echo "  restart       Restart all services"
	@echo "  status        Check service status"
	@echo "  health        Check system health"
	@echo ""
	@echo "$(GREEN)Development:$(RESET)"
	@echo "  dev           Start in development mode"
	@echo "  logs          View service logs"
	@echo "  demo          Run fraud detection demo"
	@echo "  benchmark     Run performance benchmark"
	@echo ""
	@echo "$(GREEN)Testing:$(RESET)"
	@echo "  test          Run all tests"
	@echo "  test-unit     Run unit tests only"
	@echo "  test-int      Run integration tests only"
	@echo "  lint          Run code linting"
	@echo ""
	@echo "$(GREEN)ML Operations:$(RESET)"
	@echo "  train         Train ML models"
	@echo "  evaluate      Evaluate model performance"
	@echo ""
	@echo "$(GREEN)Build & Deploy:$(RESET)"
	@echo "  build         Build Docker images"
	@echo "  clean         Clean up containers and data"
	@echo "  deploy        Deploy to production"
	@echo ""
	@echo "$(GREEN)Access URLs:$(RESET)"
	@echo "  Dashboard: http://localhost:3000"
	@echo "  API Docs:  http://localhost:8000/docs"
	@echo "  Grafana:   http://localhost:3001 (admin/admin123)"
	@echo "  MLflow:    http://localhost:5000"

# Complete setup for M4 MacBook
setup: install train build start
	@echo "$(GREEN)✅ FinSight AI setup completed successfully!$(RESET)"
	@echo ""
	@echo "$(BLUE)🚀 Quick Start:$(RESET)"
	@echo "  make demo     # Run fraud detection demo"
	@echo "  make test     # Run test suite"
	@echo ""
	@echo "$(BLUE)🌐 Access Points:$(RESET)"
	@echo "  Dashboard: http://localhost:3000"
	@echo "  API:       http://localhost:8000"
	@echo "  Grafana:   http://localhost:3001"

# Install dependencies
install:
	@echo "$(BLUE)🐍 Setting up Python environment...$(RESET)"
	@if [ ! -d "$(VENV)" ]; then \
		echo "Creating virtual environment..."; \
		$(PYTHON) -m venv $(VENV); \
	fi
	@echo "Installing dependencies..."
	@. $(VENV)/bin/activate && pip install --upgrade pip
	@. $(VENV)/bin/activate && pip install -r requirements.txt
	@if [ ! -f .env ]; then \
		echo "Creating environment file..."; \
		cp .env.example .env; \
	fi
	@mkdir -p logs data/raw data/processed mlruns
	@echo "$(GREEN)✅ Dependencies installed$(RESET)"

# Train ML models
train:
	@echo "$(BLUE)🤖 Training ML models...$(RESET)"
	@. $(VENV)/bin/activate && $(PYTHON) models/train_all.py
	@echo "$(GREEN)✅ Model training completed$(RESET)"

# Evaluate models
evaluate:
	@echo "$(BLUE)📊 Evaluating models...$(RESET)"
	@. $(VENV)/bin/activate && $(PYTHON) models/evaluate.py

# Build Docker images
build:
	@echo "$(BLUE)🐳 Building Docker images...$(RESET)"
	@docker-compose build --parallel
	@echo "$(GREEN)✅ Docker images built$(RESET)"

# Start all services
start:
	@echo "$(BLUE)🚀 Starting FinSight AI services...$(RESET)"
	@docker-compose up -d
	@echo "$(GREEN)✅ Services started!$(RESET)"
	@echo ""
	@echo "$(BLUE)🌐 Access URLs:$(RESET)"
	@echo "   API:       http://localhost:8000"
	@echo "   Dashboard: http://localhost:3000"
	@echo "   Grafana:   http://localhost:3001 (admin/admin123)"
	@echo "   MLflow:    http://localhost:5000"
	@echo ""
	@echo "Run 'make demo' to test the system"

# Start in development mode
dev:
	@echo "$(BLUE)🔄 Starting in development mode...$(RESET)"
	@. $(VENV)/bin/activate && \
	export DATABASE_URL="postgresql://postgres:postgres123@localhost:5432/finsight" && \
	export REDIS_URL="redis://localhost:6379/0" && \
	export JWT_SECRET_KEY="dev-secret-key" && \
	cd services/api && $(PYTHON) main.py &
	@echo "$(GREEN)✅ Development mode started$(RESET)"

# Stop all services
stop:
	@echo "$(YELLOW)🛑 Stopping services...$(RESET)"
	@docker-compose down
	@echo "$(GREEN)✅ Services stopped$(RESET)"

# Restart services
restart: stop start

# Check service status
status:
	@echo "$(BLUE)📊 Service Status:$(RESET)"
	@docker-compose ps

# View logs
logs:
	@docker-compose logs -f

# View specific service logs
logs-api:
	@docker-compose logs -f api

logs-producer:
	@docker-compose logs -f producer

logs-kafka:
	@docker-compose logs -f kafka

# Health check
health:
	@echo "$(BLUE)🏥 System Health Check$(RESET)"
	@echo "Checking API..."
	@curl -s http://localhost:8000/health | grep -q "healthy" && echo "$(GREEN)✅ API: Healthy$(RESET)" || echo "$(RED)❌ API: Unhealthy$(RESET)"
	@echo "Checking Dashboard..."
	@curl -s http://localhost:3000 | grep -q "FinSight" && echo "$(GREEN)✅ Dashboard: Accessible$(RESET)" || echo "$(RED)❌ Dashboard: Inaccessible$(RESET)"
	@echo "Checking containers..."
	@docker-compose ps --format "table {{.Name}}\t{{.State}}"

# Run demo
demo:
	@echo "$(BLUE)🎬 Running FinSight AI Demo...$(RESET)"
	@. $(VENV)/bin/activate && $(PYTHON) scripts/demo.py

# Run performance benchmark
benchmark:
	@echo "$(BLUE)⚡ Running performance benchmark...$(RESET)"
	@. $(VENV)/bin/activate && $(PYTHON) scripts/benchmark.py

# Run all tests
test:
	@echo "$(BLUE)🧪 Running test suite...$(RESET)"
	@. $(VENV)/bin/activate && $(PYTHON) -m pytest tests/ -v --cov=services --cov-report=html
	@echo "$(GREEN)✅ Tests completed$(RESET)"

# Run unit tests only
test-unit:
	@echo "$(BLUE)🧪 Running unit tests...$(RESET)"
	@. $(VENV)/bin/activate && $(PYTHON) -m pytest tests/unit/ -v

# Run integration tests only
test-int:
	@echo "$(BLUE)🧪 Running integration tests...$(RESET)"
	@. $(VENV)/bin/activate && $(PYTHON) -m pytest tests/integration/ -v

# Code linting
lint:
	@echo "$(BLUE)🔍 Running code linting...$(RESET)"
	@. $(VENV)/bin/activate && black --check services/ models/ tests/
	@. $(VENV)/bin/activate && isort --check-only services/ models/ tests/
	@. $(VENV)/bin/activate && flake8 services/ models/ tests/
	@echo "$(GREEN)✅ Linting completed$(RESET)"

# Format code
format:
	@echo "$(BLUE)✨ Formatting code...$(RESET)"
	@. $(VENV)/bin/activate && black services/ models/ tests/
	@. $(VENV)/bin/activate && isort services/ models/ tests/
	@echo "$(GREEN)✅ Code formatted$(RESET)"

# Security check
security:
	@echo "$(BLUE)🔒 Running security checks...$(RESET)"
	@. $(VENV)/bin/activate && bandit -r services/ models/
	@. $(VENV)/bin/activate && safety check
	@echo "$(GREEN)✅ Security checks completed$(RESET)"

# Clean up
clean:
	@echo "$(YELLOW)🧹 Cleaning up...$(RESET)"
	@docker-compose down -v --remove-orphans
	@docker system prune -f
	@echo "$(GREEN)✅ Cleanup completed$(RESET)"

# Clean everything including images
clean-all: clean
	@docker-compose down --rmi all
	@docker volume prune -f

# Generate sample data
data:
	@echo "$(BLUE)📊 Generating sample data...$(RESET)"
	@. $(VENV)/bin/activate && $(PYTHON) data/sample_generator.py

# Open dashboard in browser
open:
	@open http://localhost:3000

# Deploy to production (placeholder)
deploy:
	@echo "$(BLUE)🚀 Deploying to production...$(RESET)"
	@echo "$(YELLOW)⚠️  Production deployment not configured$(RESET)"
	@echo "Configure your deployment target in this Makefile"

# Database operations
db-reset:
	@echo "$(YELLOW)🗄️ Resetting database...$(RESET)"
	@docker-compose stop postgres
	@docker volume rm finsight-ai-m4_postgres-data || true
	@docker-compose up -d postgres
	@echo "$(GREEN)✅ Database reset$(RESET)"

# Monitoring
monitor:
	@echo "$(BLUE)📊 Opening monitoring dashboards...$(RESET)"
	@open http://localhost:3001  # Grafana
	@open http://localhost:9090  # Prometheus

# Quick development setup
quick-start: install train
	@echo "$(BLUE)⚡ Quick development start...$(RESET)"
	@docker-compose up -d postgres redis kafka mlflow grafana prometheus
	@sleep 10
	@make dev
	@echo "$(GREEN)✅ Quick start completed$(RESET)"

# Full CI simulation
ci: lint security test build
	@echo "$(GREEN)✅ CI pipeline completed successfully$(RESET)"

# Show current configuration
config:
	@echo "$(BLUE)⚙️  Current Configuration:$(RESET)"
	@echo "Python: $$(which $(PYTHON))"
	@echo "Virtual Environment: $(VENV)"
	@echo "Docker: $$(docker --version)"
	@echo "Docker Compose: $$(docker-compose --version)"
	@if [ -f .env ]; then echo "Environment file: ✅"; else echo "Environment file: ❌"; fi
	@if [ -d $(VENV) ]; then echo "Virtual environment: ✅"; else echo "Virtual environment: ❌"; fi

# Update dependencies
update:
	@echo "$(BLUE)📦 Updating dependencies...$(RESET)"
	@. $(VENV)/bin/activate && pip install --upgrade pip
	@. $(VENV)/bin/activate && pip install --upgrade -r requirements.txt
	@echo "$(GREEN)✅ Dependencies updated$(RESET)"

# Backup data
backup:
	@echo "$(BLUE)💾 Creating backup...$(RESET)"
	@mkdir -p backups
	@docker run --rm -v finsight-ai-m4_postgres-data:/data -v $$(pwd)/backups:/backup alpine tar czf /backup/postgres-backup-$$(date +%Y%m%d-%H%M%S).tar.gz -C /data .
	@echo "$(GREEN)✅ Backup created in backups/$(RESET)"

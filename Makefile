.PHONY: help install test run clean docker-build docker-run docker-stop lint format

# Default target
help:
	@echo "Statistical Inference Copilot - Available Commands"
	@echo "================================================"
	@echo ""
	@echo "Development:"
	@echo "  install     Install Python dependencies"
	@echo "  test        Run tests with pytest"
	@echo "  lint        Run code linting with flake8"
	@echo "  format      Format code with black"
	@echo "  run         Run the application locally"
	@echo "  clean       Clean Python cache and temporary files"
	@echo ""
	@echo "Docker:"
	@echo "  docker-build    Build all Docker images"
	@echo "  docker-run      Start services with Docker Compose"
	@echo "  docker-stop     Stop all Docker services"
	@echo "  docker-logs     View Docker service logs"
	@echo ""
	@echo "R Service:"
	@echo "  r-install   Install R dependencies"
	@echo "  r-run       Start R Plumber service"
	@echo ""
	@echo "Ollama:"
	@echo "  ollama-install Install Ollama"
	@echo "  ollama-pull    Pull LLM model"
	@echo "  ollama-serve   Start Ollama service"
	@echo ""
	@echo "Utilities:"
	@echo "  setup       Complete setup (install + R + Ollama)"
	@echo "  start       Start all services (Windows)"
	@echo "  start-unix  Start all services (Unix/Linux)"
	@echo "  health      Check health of all services"

# Development commands
install:
	pip install -r requirements.txt
	pip install -r requirements-dev.txt

test:
	python -m pytest tests/ -v --cov=. --cov-report=html

lint:
	flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics
	flake8 . --count --exit-zero --max-complexity=10 --max-line-length=127 --statistics

format:
	black . --line-length=127
	isort .

run:
	python main.py

clean:
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name "htmlcov" -exec rm -rf {} +
	find . -type f -name ".coverage" -delete
	find . -type f -name "*.log" -delete

# Docker commands
docker-build:
	docker-compose build --no-cache

docker-run:
	docker-compose up -d

docker-stop:
	docker-compose down

docker-logs:
	docker-compose logs -f

# R Service commands
r-install:
	@echo "Installing R dependencies..."
	@cd r_service && Rscript -e "install.packages(c('plumber', 'ggplot2', 'dplyr', 'car', 'nortest', 'corrplot', 'moments', 'broom', 'readxl', 'writexl', 'jsonlite', 'httr', 'magrittr', 'stringr', 'tidyr', 'purrr', 'forcats', 'scales', 'gridExtra', 'RColorBrewer', 'viridis', 'ggrepel', 'ggthemes', 'plotly', 'DT', 'shiny', 'rmarkdown', 'knitr', 'pandoc', 'tinytex'), repos='https://cran.rstudio.com/')"

r-run:
	@echo "Starting R Plumber service..."
	@cd r_service && Rscript start_plumber.R

# Ollama commands
ollama-install:
	@echo "Installing Ollama..."
	@if [ "$(OS)" = "Windows_NT" ]; then \
		echo "Please download Ollama from https://ollama.ai/download for Windows"; \
	else \
		curl -fsSL https://ollama.ai/install.sh | sh; \
	fi

ollama-pull:
	@echo "Pulling LLM model..."
	ollama pull llama3.1:8b-instruct

ollama-serve:
	@echo "Starting Ollama service..."
	ollama serve

# Setup and startup commands
setup: install r-install ollama-install ollama-pull
	@echo "Setup complete! Use 'make start' or 'make start-unix' to start services"

start:
	@echo "Starting services on Windows..."
	start.bat

start-unix:
	@echo "Starting services on Unix/Linux..."
	chmod +x start.sh
	./start.sh

# Health check
health:
	@echo "Checking service health..."
	@echo "FastAPI: $$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/health || echo "DOWN")"
	@echo "R Service: $$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8001/health || echo "DOWN")"
	@echo "Ollama: $$(curl -s -o /dev/null -w "%{http_code}" http://localhost:11434/api/tags || echo "DOWN")"

# Development environment setup
dev-setup: install
	pip install pre-commit
	pre-commit install

# Production deployment
deploy: docker-build docker-run
	@echo "Deployment complete! Services are running in Docker containers"

# Backup and restore
backup:
	@echo "Creating backup..."
	@mkdir -p backups/$$(date +%Y%m%d_%H%M%S)
	@cp -r uploads backups/$$(date +%Y%m%d_%H%M%S)/
	@cp -r reports backups/$$(date +%Y%m%d_%H%M%S)/
	@echo "Backup created in backups/$$(date +%Y%m%d_%H%M%S)/"

# Monitoring
monitor:
	@echo "Monitoring services..."
	@while true; do \
		make health; \
		echo "--- $$(date) ---"; \
		sleep 30; \
	done

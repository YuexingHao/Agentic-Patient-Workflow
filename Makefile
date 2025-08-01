.PHONY: help dev-up dev-down install test lint format clean ingest repro train eval api

# Default target
help:
	@echo "Available commands:"
	@echo "  install     - Install all dependencies"
	@echo "  install-core - Install core dependencies only"
	@echo "  install-ml  - Install ML dependencies only"
	@echo "  install-data - Install data processing dependencies"
	@echo "  install-api - Install API dependencies"
	@echo "  install-dev - Install development tools"
	@echo "  install-all - Install all dependencies in stages"
	@echo "  dev-up      - Start development services (pgvector, qdrant, mlflow)"
	@echo "  dev-down    - Stop development services"
	@echo "  test        - Run tests"
	@echo "  lint        - Run linting"
	@echo "  format      - Format code"
	@echo "  clean       - Clean cache and temporary files"
	@echo "  ingest      - Ingest data for a category (usage: make ingest cat=<category>)"
	@echo "  repro       - Run DVC pipeline stage (usage: make repro stage=<stage>)"
	@echo "  train       - Train a model (usage: make train family=<model_family>)"
	@echo "  eval        - Evaluate a model (usage: make eval family=<model_family>)"
	@echo "  api         - Start the API server"

# Installation
install:
	pip install -r requirements/all.txt
	pre-commit install
	dvc init

install-core:
	pip install -r requirements/core.txt

install-ml:
	pip install -r requirements/ml.txt

install-data:
	pip install -r requirements/data.txt

install-api:
	pip install -r requirements/api.txt

install-dev:
	pip install -r requirements/dev.txt

install-security:
	pip install -r requirements/security.txt

install-cloud:
	pip install -r requirements/cloud.txt

install-all: install-core install-ml install-data install-api install-dev install-security install-cloud

# Development services
dev-up:
	docker-compose up -d

dev-down:
	docker-compose down

# Code quality
test:
	pytest tests/ -v --cov=. --cov-report=html

lint:
	flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics
	flake8 . --count --exit-zero --max-complexity=10 --max-line-length=127 --statistics
	mypy .

format:
	black .
	isort .

clean:
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf .pytest_cache/
	rm -rf htmlcov/
	rm -rf .coverage

# Data operations
ingest:
	@if [ -z "$(cat)" ]; then \
		echo "Usage: make ingest cat=<category>"; \
		echo "Available categories: medication-info, symptom-data, provider-directory, epidemiology"; \
		exit 1; \
	fi
	dvc repro ingest_$(cat)

repro:
	@if [ -z "$(stage)" ]; then \
		echo "Usage: make repro stage=<stage>"; \
		echo "Available stages: ingest_*, chunk_clean_*, embed_*, split_*, train_*, evaluate_*, register_*"; \
		exit 1; \
	fi
	dvc repro $(stage)

# Model operations
train:
	@if [ -z "$(family)" ]; then \
		echo "Usage: make train family=<model_family>"; \
		echo "Available families: bert-small, gpt-light"; \
		exit 1; \
	fi
	dvc repro train_$(family)

eval:
	@if [ -z "$(family)" ]; then \
		echo "Usage: make eval family=<model_family>"; \
		echo "Available families: bert-small, gpt-light"; \
		exit 1; \
	fi
	dvc repro evaluate_$(family)

# API
api:
	uvicorn api.main:app --reload --host 0.0.0.0 --port 8000

# Database operations
db-migrate:
	alembic upgrade head

db-seed:
	python scripts/seed_database.py

# DVC operations
dvc-pull:
	dvc pull

dvc-push:
	dvc push

dvc-status:
	dvc status

# MLflow operations
mlflow-ui:
	mlflow ui --host 0.0.0.0 --port 5000

# Docker operations
build-api:
	docker build -f docker/api.Dockerfile -t novitas-api:latest .

build-training:
	docker build -f docker/base.Dockerfile -t novitas-training:latest .

# Utility commands
logs:
	docker-compose logs -f

shell:
	docker-compose exec api bash

# Production helpers
deploy-staging:
	@echo "Deploying to staging..."
	# Add your staging deployment commands here

deploy-prod:
	@echo "Deploying to production..."
	# Add your production deployment commands here

# Security checks
security-scan:
	detect-secrets scan --baseline .secrets.baseline
	pre-commit run detect-secrets --all-files

# Documentation
docs-serve:
	mkdocs serve

docs-build:
	mkdocs build

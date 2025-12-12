.PHONY: help install test lint format clean-cache ingest clean standardize pipeline repro

# Default target
help:
	@echo "Available commands:"
	@echo "  install     - Install all dependencies"
	@echo "  install-core - Install core dependencies only"
	@echo "  install-data - Install data processing dependencies"
	@echo "  install-dev - Install development tools"
	@echo "  install-all - Install all dependencies in stages"
	@echo "  test        - Run tests"
	@echo "  lint        - Run linting"
	@echo "  format      - Format code"
	@echo "  clean-cache - Clean cache and temporary files"
	@echo "  ingest      - Ingest data for a category (usage: make ingest cat=<category>)"
	@echo "  clean       - Clean data for a category (usage: make clean cat=<category>)"
	@echo "  standardize - Standardize data for a category (usage: make standardize cat=<category>)"
	@echo "  pipeline    - Run full pipeline for a category (usage: make pipeline cat=<category>)"
	@echo "  repro       - Run DVC pipeline stage (usage: make repro stage=<stage>)"

# Installation
install:
	pip install -r requirements/all.txt
	dvc init

install-core:
	pip install -r requirements/core.txt

install-data:
	pip install -r requirements/data.txt

install-dev:
	pip install -r requirements/dev.txt

install-security:
	pip install -r requirements/security.txt

install-cloud:
	pip install -r requirements/cloud.txt

install-all: install-core install-data install-dev install-security install-cloud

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

clean-cache:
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
		echo "Available stages: ingest_*, clean_*, standardize_*"; \
		exit 1; \
	fi
	dvc repro $(stage)

# Data pipeline commands
clean:
	@if [ -z "$(cat)" ]; then \
		echo "Usage: make clean cat=<category>"; \
		echo "Available categories: symptom-data"; \
		exit 1; \
	fi
	dvc repro clean_$(cat)

standardize:
	@if [ -z "$(cat)" ]; then \
		echo "Usage: make standardize cat=<category>"; \
		echo "Available categories: symptom-data"; \
		exit 1; \
	fi
	dvc repro standardize_$(cat)

pipeline:
	@if [ -z "$(cat)" ]; then \
		echo "Usage: make pipeline cat=<category>"; \
		echo "Available categories: symptom-data"; \
		echo "Runs full pipeline: ingest → clean → standardize"; \
		exit 1; \
	fi
	dvc repro standardize_$(cat)

# DVC operations
dvc-pull:
	dvc pull

dvc-push:
	dvc push

dvc-status:
	dvc status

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

# Documentation
docs-serve:
	mkdocs serve

docs-build:
	mkdocs build

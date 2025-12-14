.PHONY: help install test lint format clean-cache ingest classify clean standardize pipeline upload version web

# Default target
help:
	@echo "Data Pipeline Commands:"
	@echo "  pipeline cat=<category>  - Run full pipeline (ingest → classify → clean → standardize)"
	@echo "  ingest cat=<category>    - Ingest data"
	@echo "  classify cat=<category>   - Classify data"
	@echo "  clean cat=<category>     - Clean data"
	@echo "  standardize cat=<category> - Standardize data"
	@echo ""
	@echo "Other Commands:"
	@echo "  install                  - Install dependencies (core + data)"
	@echo "  upload cat=<cat> file=<path> - Upload a file"
	@echo "  version cat=<cat> action=<action> - Version management"
	@echo "  web                      - Start web interface (http://localhost:5000)"
	@echo "  test                     - Run tests"
	@echo "  lint                     - Run linting"
	@echo "  format                   - Format code"
	@echo "  clean-cache              - Clean cache files"

# Installation
install:
	pip install -r requirements/core.txt -r requirements/data.txt -r requirements/cloud.txt

# Code quality
test:
	pytest tests/ -v

lint:
	flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics
	flake8 . --count --exit-zero --max-complexity=10 --max-line-length=127 --statistics

format:
	black .
	isort .

clean-cache:
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	rm -rf .pytest_cache/ htmlcov/ .coverage

# Data pipeline commands
ingest:
	@test -n "$(cat)" || (echo "Usage: make ingest cat=<category>"; exit 1)
	python pipelines/ingest_data.py $(cat)

classify:
	@test -n "$(cat)" || (echo "Usage: make classify cat=<category>"; exit 1)
	python pipelines/classify_data.py $(cat)

clean:
	@test -n "$(cat)" || (echo "Usage: make clean cat=<category>"; exit 1)
	python pipelines/clean_data.py $(cat)

standardize:
	@test -n "$(cat)" || (echo "Usage: make standardize cat=<category>"; exit 1)
	python pipelines/standardize_data.py $(cat)

pipeline:
	@test -n "$(cat)" || (echo "Usage: make pipeline cat=<category>"; exit 1)
	python pipelines/ingest_data.py $(cat) && \
	python pipelines/classify_data.py $(cat) && \
	python pipelines/clean_data.py $(cat) && \
	python pipelines/standardize_data.py $(cat)

# Upload
upload:
	@test -n "$(cat)" || (echo "Usage: make upload cat=<category> file=<path>"; exit 1)
	@test -n "$(file)" || (echo "Error: Must specify file=<path>"; exit 1)
	python scripts/upload_tool.py --category $(cat) --file $(file)

# Version management
version:
	@test -n "$(cat)" || (echo "Usage: make version cat=<category> action=<create|list|current>"; exit 1)
	@test -n "$(action)" || (echo "Usage: make version cat=<category> action=<create|list|current>"; exit 1)
	@if [ "$(action)" = "create" ]; then \
		python scripts/version_manager.py $(cat) --create $(or $(type),minor) --summary "$(summary)"; \
	elif [ "$(action)" = "list" ]; then \
		python scripts/version_manager.py $(cat) --list; \
	elif [ "$(action)" = "current" ]; then \
		python scripts/version_manager.py $(cat) --current; \
	else \
		echo "Invalid action: $(action). Use create, list, or current"; \
		exit 1; \
	fi

# Web interface
web:
	python web/run.py

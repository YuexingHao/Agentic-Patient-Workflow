.PHONY: help install test lint format clean-cache upload version web mongodb-setup mongodb-verify mongodb-stats mongodb-backup mongodb-repair

# Python executable (use python3 by default, can be overridden)
PYTHON := python3
VENV := .venv
VENV_PYTHON := $(VENV)/bin/python
VENV_PIP := $(VENV)/bin/pip

# Default target
help:
	@echo "Upload & Processing Commands:"
	@echo "  upload cat=<cat> file=<path> - Upload a file to S3 raw bucket"
	@echo "  web                      - Start web interface (http://localhost:5001)"
	@echo "  phi-scan files='<paths>' - Scan files for potential PHI/PII patterns"
	@echo ""
	@echo "Other Commands:"
	@echo "  install                  - Install dependencies (core + data)"
	@echo "  version cat=<cat> action=<action> - Version management"
	@echo "  test                     - Run tests"
	@echo "  lint                     - Run linting"
	@echo "  format                   - Format code"
	@echo "  clean-cache              - Clean cache files"
	@echo ""
	@echo "MongoDB Commands:"
	@echo "  mongodb-setup            - Setup MongoDB collections with schema validation"
	@echo "  mongodb-verify           - Verify collections match expected schemas"
	@echo "  mongodb-stats            - Display database statistics"
	@echo "  mongodb-backup          - Backup database (use: make mongodb-backup output=backup.json)"
	@echo "  mongodb-repair           - Check and repair collections"

# Create virtual environment if it doesn't exist
$(VENV):
	$(PYTHON) -m venv $(VENV)
	$(VENV)/bin/pip install --upgrade pip

# Installation
install: $(VENV)
	$(VENV_PIP) install -r requirements/core.txt -r requirements/data.txt -r requirements/cloud.txt -r requirements/web.txt

# Code quality
test: $(VENV)
	$(VENV_PYTHON) -m pytest tests/ -v

lint: $(VENV)
	$(VENV_PYTHON) -m flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics
	$(VENV_PYTHON) -m flake8 . --count --exit-zero --max-complexity=10 --max-line-length=127 --statistics

format: $(VENV)
	$(VENV_PYTHON) -m black .
	$(VENV_PYTHON) -m isort .

clean-cache:
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	rm -rf .pytest_cache/ htmlcov/ .coverage

# Upload
upload: $(VENV)
	@test -n "$(cat)" || (echo "Usage: make upload cat=<category> file=<path>"; exit 1)
	@test -n "$(file)" || (echo "Error: Must specify file=<path>"; exit 1)
	$(VENV_PYTHON) scripts/upload_tool.py --category $(cat) --file $(file)

# Version management
version: $(VENV)
	@test -n "$(cat)" || (echo "Usage: make version cat=<category> action=<create|list|current>"; exit 1)
	@test -n "$(action)" || (echo "Usage: make version cat=<category> action=<create|list|current>"; exit 1)
	@if [ "$(action)" = "create" ]; then \
		$(VENV_PYTHON) scripts/version_manager.py $(cat) --create $(or $(type),minor) --summary "$(summary)"; \
	elif [ "$(action)" = "list" ]; then \
		$(VENV_PYTHON) scripts/version_manager.py $(cat) --list; \
	elif [ "$(action)" = "current" ]; then \
		$(VENV_PYTHON) scripts/version_manager.py $(cat) --current; \
	else \
		echo "Invalid action: $(action). Use create, list, or current"; \
		exit 1; \
	fi

# Web interface
web: $(VENV)
	FLASK_PORT=5001 $(VENV_PYTHON) web/run.py

# MongoDB management
mongodb-setup: $(VENV)
	$(VENV_PYTHON) scripts/mongodb_setup.py

mongodb-verify: $(VENV)
	$(VENV_PYTHON) scripts/mongodb_verify.py

mongodb-stats: $(VENV)
	$(VENV_PYTHON) scripts/mongodb_manager.py stats

mongodb-backup: $(VENV)
	@test -n "$(output)" || (echo "Usage: make mongodb-backup output=<path>"; exit 1)
	$(VENV_PYTHON) scripts/mongodb_manager.py backup --output $(output)

mongodb-repair: $(VENV)
	$(VENV_PYTHON) scripts/mongodb_repair.py --check

# PHI / PII scanning helper
phi-scan: $(VENV)
	@test -n "$(files)" || (echo "Usage: make phi-scan files='<paths or glob>'"; exit 1)
	$(VENV_PYTHON) scripts/phi_detector.py $(files)

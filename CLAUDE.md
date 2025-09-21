# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Plan & Review

### Before starting work
- Always in plan mode to make a plan
- After get the plan, make sure you Write the plan to .claude/tasks/TASK_NAME.md
- The plan should be a detailed implementation plan and the reasoning behind them, as well as tasks broken down.
- If the task require external knowledge or certain package, also research to get latest knowledge (Use Task tool for research)
- Don't over plan it, always think MVP.
- Once you write the plan, firstly ask me to review it. Do not continue until I approve the plan.

### While implementing
- You should update the plan as you work.
- After you complete tasks in the plan, you should update and append detailed descriptions of the changes you made, so following tasks can be easily hand over to other engineers.

## Project Overview

Novitas Model-Ops & Knowledge-Base Repository is a healthcare AI platform providing the intelligence layer for the Novitas Health Concierge web application. It manages the complete machine learning lifecycle from data ingestion through model deployment, with a focus on healthcare data across multiple categories (medication-info, symptom-data, provider-directory, epidemiology).

## Key Architecture Concepts

- **Dataset Categories**: Logical domains like `medication-info`, `symptom-data`, `provider-directory`, `epidemiology`
- **Model Families**: Codebase groups that train models (e.g., `bert-small`, `gpt-light`)
- **Model Variants**: Concrete checkpoints like `medication-bert-small-v2.3`
- **Data Versions**: DVC-tracked snapshots of all inputs used to generate model variants

## Quick Reference Commands

```bash
# Essential commands for rapid development
pytest -m "not slow"                       # Run only fast tests
python training/train.py --config-name=bert-small --lr=3e-5  # Direct training with overrides
dvc repro split_symptom-data               # Run single DVC stage
make api                                   # Start API on :8000 with auto-reload
```

## Development Commands

### Environment Setup
```bash
# Install dependencies (modular requirements system)
make install          # All dependencies
make install-core     # Core dependencies only
make install-ml       # ML dependencies only
make install-api      # API dependencies only
make install-dev      # Development tools

# Start development services
make dev-up           # Starts pgvector, qdrant, mlflow, redis, minio, prometheus, grafana
make dev-down         # Stops all services
```

### Testing & Quality
```bash
# Run tests with coverage
make test             # pytest with coverage report

# Code quality checks
make lint             # flake8 + mypy
make format           # black + isort
make security-scan    # detect-secrets + PHI detection

# Clean up
make clean            # Remove pyc, cache, coverage files
```

### Data Pipeline Operations
```bash
# Data ingestion (per category)
make ingest cat=symptom-data                    # Available: medication-info, symptom-data, provider-directory, epidemiology
make ingest cat=medication-info

# DVC pipeline stages
make repro stage=split_symptom-data             # Run specific stage
make repro stage=embed_medication-info
dvc repro                                       # Run entire pipeline
dvc status                                      # Check pipeline status

# DVC data management
dvc pull                                        # Pull remote data
dvc push                                        # Push data to remote
```

### Model Training & Evaluation
```bash
# Training (per model family)
make train family=bert-small                    # Specialized small models
make train family=gpt-light                     # General large models

# Direct training with Hydra configs
python training/train.py experiment=bert-small lr=3e-5
python training/train.py experiment=gpt-light

# Evaluation
make eval family=bert-small
python evaluation/eval.py model_family=bert-small

# MLflow UI for experiment tracking
make mlflow-ui                                  # Access at http://localhost:5000
```

### API Development
```bash
# Start local API server
make api              # Runs on http://localhost:8000

# Database operations
make db-migrate       # Run Alembic migrations
make db-seed          # Seed database with test data
```

### Container Operations
```bash
# Build images
make build-api        # FastAPI service image
make build-training   # Training environment image

# Utility commands
make logs             # View container logs
make shell            # Access API container shell
```

## Core Architecture

### Data Pipeline Flow (7-Stage DVC Pipeline)
The system follows a structured DVC pipeline per dataset category:
1. **ingest_<category>**: Raw data ingestion with provenance tracking
2. **chunk_clean_<category>**: Text processing, cleaning, PHI redaction  
3. **embed_<category>**: Vector embedding generation (pgvector/Qdrant)
4. **split_<category>**: Deterministic train/val/test splits
5. **train_<model_family>**: Hydra-driven fine-tuning
6. **evaluate_<model_family>**: Metrics + safety/bias/PHI checks
7. **register_<model_family>**: MLflow registry + Docker image build

### Model Architecture Strategy
- **Small Specialized Models** (`bert-small`): Category-specific models for medication-info and symptom-data
- **Large General Models** (`gpt-light`): Multi-category models trained on all healthcare domains

### API Architecture
- **Hybrid Search**: BM25 keyword + vector similarity
- **Dynamic Routing**: Auto-detects query category → selects appropriate dataset/model
- **Key Endpoints**: 
  - `/query?category=auto` (retrieval with citations)
  - `/chat` (streaming inference)
- **Authentication**: Auth0 JWT with role-based category access

### Directory Structure Logic
```
data/              # Raw and interim data (DVC-tracked)
├── <category>/    # medication-info, symptom-data, etc.
│   ├── raw/       # Original ingested data
│   └── interim/   # Processed, cleaned chunks

datasets/          # Ready-to-train splits
├── <category>/    # Arrow/Parquet format
│   ├── train/
│   ├── val/
│   └── test/

models/            # Trained model checkpoints
├── <category>/    # For specialized models
│   └── <family>/ 
└── general-health/ # For multi-category models
    └── <family>/
```

## Security & Compliance

### PHI Protection
- Encrypted at rest (S3 SSE-KMS, Postgres TDE, Qdrant TLS/AES)
- De-identification via Microsoft Presidio (regex + ML)
- Custom PHI detector in pre-commit hooks (`scripts/phi_detector.py`)
- Evaluation pipeline includes HIPAA compliance checks

### Development Practices
- Pre-commit hooks enforce security scanning and PHI detection
- All secrets via environment variables (see `env.example`)
- OIDC-based GitHub Actions with least-privilege cloud roles
- Audit logging: Postgres + MLflow events (7-year retention)

## Configuration Management

### Environment Variables
Copy `env.example` to `.env` and configure:
- MLflow tracking URI, AWS credentials
- Database connections, vector store settings
- API authentication, CORS origins

### Hydra Configuration
- Main config: `experiments/config.yaml`
- Override with CLI args: `python training/train.py experiment=gpt-light lr=1e-4`
- Supports automatic device detection, mixed precision training

### Requirements Structure
Modular requirements system in `requirements/`:
- `core.txt`: Essential dependencies
- `ml.txt`: PyTorch, transformers, datasets
- `api.txt`: FastAPI, uvicorn
- `data.txt`: DVC, pandas, data processing
- `dev.txt`: Testing, linting, formatting tools
- `security.txt`: PHI detection, secrets scanning

## Testing Strategy

### Test Execution
```bash
pytest tests/ -v --cov=. --cov-report=html    # Full test suite with coverage
pytest tests/unit/                             # Unit tests only  
pytest tests/integration/                      # Integration tests only
pytest -m "not slow"                          # Skip slow tests (recommended for development)
pytest -k "test_function_name"                # Run specific test
```

### CI/CD Pipeline
- **ci.yml**: Pre-commit checks, unit tests, light DVC smoke tests
- **nightly_train.yml**: Full GPU training pipeline with staging deployment
- Manual production promotion via GitHub Release or chat-ops

## Monitoring & Observability

### Development Services (docker-compose)
- **PostgreSQL** (pgvector): `:5432` - Vector storage + metadata
- **Qdrant**: `:6333` - Production vector database
- **MLflow**: `:5000` - Experiment tracking + model registry
- **Redis**: `:6379` - Caching + session storage
- **MinIO**: `:9000` - S3-compatible local storage
- **Prometheus**: `:9090` - Metrics collection
- **Grafana**: `:3000` - Metrics visualization (admin/admin)

## Project-Specific Patterns

### Data Versioning with DVC
- DVC tracks all data transformations with Git-LFS backend
- Deterministic hash-based splitting prevents data leakage
- Provenance metadata stored in `data/<category>/meta.json`
- Use `dvc.yaml` to understand pipeline dependencies between stages

### Model Deployment Flow
- Models registered in MLflow transition through staging → production
- Docker images built automatically on successful training
- Kubernetes manifests provided in `infra/` directory
- Manual production promotion required for safety

### Healthcare Domain Considerations
- Task-specific metrics (EM/F1/Rouge) + domain safety checks
- Toxicity, bias, and hallucination detection in evaluation pipeline
- HIPAA-compliant audit logging and data retention policies
- PHI detection runs in pre-commit hooks via `scripts/phi_detector.py`

### Working with Categories
When adding new healthcare categories:
1. Create data ingestion pipeline in `pipelines/ingest_<category>.py`
2. Add corresponding DVC stages to `dvc.yaml`
3. Update model training configs in `experiments/`
4. Configure vector store collections for the new category

## Code Style Guidelines

### Variable Naming
- Use descriptive, full-word variable names instead of abbreviations
- Prefer `healthcare_category` over `cat`, `model_family_name` over `family`
- Use `dataset_directory_path` instead of `dataset_path`
- Choose `evaluation_metrics` over `eval_results`

### Development Workflow Tips
- Always run `make format lint` before committing
- Use `pytest -m "not slow"` for faster iteration during development
- Check `dvc status` before running pipeline stages to understand dependencies
- Monitor MLflow UI during training to track experiment progress
- Copy `env.example` to `.env` and configure for local development
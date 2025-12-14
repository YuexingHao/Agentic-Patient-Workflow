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

Novitas Data Processing Pipeline is a healthcare data management system focused on data ingestion, cleaning, standardization, and classification. It provides a structured pipeline for processing healthcare datasets across multiple categories (medical-dictionaries, clinical-data, reference-data, medical-conversations, epidemiology-data) with configurable cleaning rules, schema validation, and data quality checks.

## Key Architecture Concepts

- **Dataset Categories**: Logical domains like `medical-dictionaries`, `clinical-data`, `reference-data`, `medical-conversations`, `epidemiology-data`
- **Data Versions**: Semantic versioning (major.minor.patch) tracked in metadata for reproducibility
- **Classification System**: Three-level classification (Primary Type, Secondary Type, Content Category)
- **Pipeline Stages**: ingest → classify → clean → standardize

## Quick Reference Commands

```bash
# Data Pipeline Operations
make ingest cat=medical-dictionaries          # Ingest data for a category
make classify cat=medical-dictionaries        # Classify ingested data
make clean cat=medical-dictionaries            # Clean data
make standardize cat=medical-dictionaries      # Standardize data
make pipeline cat=medical-dictionaries        # Run full pipeline

# Upload Operations
make upload cat=medical-dictionaries file=path/to/file.json  # Upload a file

# Version Management
make version cat=medical-dictionaries action=create type=minor summary="Description"
make version cat=medical-dictionaries action=list
make version cat=medical-dictionaries action=current

# Development
make test                # Run tests
make lint                # Run linting
make format              # Format code
make clean-cache         # Clean cache files
```

## Development Commands

### Environment Setup
```bash
# Install dependencies (modular requirements system)
make install          # Core + data dependencies (recommended)
make install-core     # Core dependencies only
make install-data     # Data processing dependencies
make install-dev      # Development tools (optional)
make install-cloud    # Cloud storage libraries (optional)
make install-security # Security tools (optional)
```

### Testing & Quality
```bash
# Run tests
make test             # pytest with coverage report

# Code quality checks
make lint             # flake8
make format           # black + isort

# Clean up
make clean-cache      # Remove pyc, cache, coverage files
```

### Data Pipeline Operations
```bash
# Data ingestion (per category) - works with all 5 categories
make ingest cat=medical-dictionaries
make ingest cat=clinical-data
make ingest cat=reference-data
make ingest cat=medical-conversations
make ingest cat=epidemiology-data

# Classification
make classify cat=clinical-data

# Data cleaning
make clean cat=reference-data

# Data standardization
make standardize cat=medical-dictionaries

# Full pipeline (ingest → classify → clean → standardize)
make pipeline cat=epidemiology-data
```

### Upload Operations
```bash
# Upload single file (works with any category)
make upload cat=clinical-data file=path/to/file.json
make upload cat=medical-conversations file=path/to/file.json

# Upload via CLI tool
python scripts/upload_tool.py --category clinical-data --file path/to/file.json
python scripts/upload_tool.py --category reference-data --directory path/to/dir --recursive
```

### Version Management
```bash
# Create new version
make version cat=medical-dictionaries action=create type=minor summary="Description"

# List all versions
make version cat=medical-dictionaries action=list

# Show current version
make version cat=medical-dictionaries action=current

# Via Python script
python scripts/version_manager.py medical-dictionaries --create minor --summary "Description"
python scripts/version_manager.py medical-dictionaries --list
python scripts/version_manager.py medical-dictionaries --current
```

## Core Architecture

### Data Pipeline Flow (4-Stage Pipeline)
The system follows a structured pipeline per dataset category:
1. **ingest**: Raw data ingestion with provenance tracking and metadata generation (generic pipeline)
2. **classify**: Automatic classification based on content, filename patterns, and configuration
3. **clean**: Data cleaning, normalization, duplicate removal, and PHI detection (optional, generic pipeline)
4. **standardize**: Schema validation, field mapping, and data quality checks (generic pipeline)

All pipelines are generic and work with any category via configuration in `dataset_configs.yaml`.

### Classification System
Three-level classification structure:
- **Primary Type**: `structured`, `unstructured_text`, `semi_structured`
- **Secondary Type**: `medical_dictionaries`, `clinical_data`, `reference_data`, `medical_conversations`, `epidemiology_data`
- **Content Category**: Granular subcategories (16 total) - see `docs/MEDICAL_DATA_CLASSIFICATIONS.md`

### Directory Structure
```
# Note: Actual data is stored in AWS S3 buckets
# Local data/ directory is only for temporary operations

S3 Structure:
s3://<raw-bucket>/<category>/raw/          # Raw ingested data
s3://<processed-bucket>/<category>/cleaned/ # Cleaned data
s3://<processed-bucket>/<category>/standardized/ # Standardized data
s3://<processed-bucket>/<category>/metadata/    # Metadata and versioning
    ├── meta.json              # Main metadata file
    ├── classifications.json   # Classification results
    └── versions.json          # Version history

config/                    # Configuration
├── dataset_configs.yaml  # Dataset-specific configurations
└── config_loader.py      # Configuration loader utility

pipelines/                 # Data processing pipelines
├── base_ingestion.py     # Base ingestion class
├── ingest_data.py        # Generic ingestion pipeline
├── classify_data.py      # Data classification pipeline
├── clean_data.py         # Generic cleaning pipeline
└── standardize_data.py   # Generic standardization pipeline

scripts/                   # Utility scripts
├── phi_detector.py       # PHI detection utility
├── upload_tool.py        # CLI upload tool
└── version_manager.py    # Version management utility
```

## Security & Compliance

### PHI Protection
- PHI detection via `scripts/phi_detector.py` (optional, configurable per dataset)
- Patterns for SSN, MRN, Patient IDs, Credit Cards
- Pre-commit hooks can enforce PHI scanning

### Development Practices
- All secrets via environment variables (see `env.example`)
- Audit logging via metadata tracking
- Data provenance tracking in metadata files

## Configuration Management

### Environment Variables
Copy `env.example` to `.env` and configure:
- `USER_EMAIL`: User email for provenance tracking
- `UPLOAD_METHOD`: Upload method tracking (default: "pipeline")
- Logging configuration

### Dataset Configuration
Main config: `config/dataset_configs.yaml`
- Classification settings (primary_type, secondary_type, content_category)
- Upload validation rules (file size, formats, required fields)
- Cleaning rules (normalize_whitespace, remove_duplicates, PHI detection)
- Standardization schema and field mappings
- Versioning configuration (semantic versioning, auto-increment)

### Requirements Structure
Modular requirements system in `requirements/`:
- `core.txt`: Essential dependencies (dotenv, pyyaml, click)
- `data.txt`: Data processing (pandas, numpy, pyarrow, openpyxl) + optional (pdfplumber, requests)
- `dev.txt`: Testing, linting, formatting tools (pytest, black, isort, flake8)
- `security.txt`: Currently unused (custom PHI detector implemented)
- `cloud.txt`: Cloud storage (boto3 for AWS S3) - other cloud providers not implemented

## Testing Strategy

### Test Execution
```bash
make test                 # Run all tests
pytest tests/ -v         # Verbose test output
```

## Project-Specific Patterns

### Data Versioning
- Semantic versioning (major.minor.patch) via `scripts/version_manager.py`
- Version metadata stored in S3: `s3://<processed-bucket>/<category>/metadata/versions.json`
- Automatic version creation on ingestion/upload (configurable)

### Classification Workflow
- Automatic classification based on:
  - Filename patterns
  - File extensions
  - Content analysis (keyword matching)
  - Configuration overrides
- Results saved to S3: `s3://<processed-bucket>/<category>/metadata/classifications.json`
- Classification summary added to main metadata file

### Working with Categories
When adding new healthcare categories:
1. Add configuration to `config/dataset_configs.yaml`
2. Use existing generic pipelines (no new files needed)
3. (Optional) Extend `BaseIngestionPipeline` for custom ingestion logic

## Code Style Guidelines

### Variable Naming
- Use descriptive, full-word variable names
- Prefer `category` over `cat` in code (though Makefile uses `cat` for brevity)
- Use `dataset_config` instead of `config`
- Choose `classification` over `class`

### Development Workflow Tips
- Always run `make format lint` before committing
- Check classification patterns in `pipelines/classify_data.py` when adding new data types
- Review `config/dataset_configs.yaml` for configuration examples
- Check metadata files in S3: `s3://<processed-bucket>/<category>/metadata/` to understand data structure

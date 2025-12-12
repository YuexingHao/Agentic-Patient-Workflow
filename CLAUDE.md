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

Novitas Data Processing Pipeline is a healthcare data management system focused on data ingestion, cleaning, standardization, and classification. It provides a structured pipeline for processing healthcare datasets across multiple categories (symptom-data, medication-info, provider-directory, epidemiology) with configurable cleaning rules, schema validation, and data quality checks.

## Key Architecture Concepts

- **Dataset Categories**: Logical domains like `symptom-data`, `medication-info`, `provider-directory`, `epidemiology`
- **Data Versions**: Semantic versioning (major.minor.patch) tracked in metadata for reproducibility
- **Classification System**: Three-level classification (Primary Type, Secondary Type, Content Category)
- **Pipeline Stages**: ingest → classify → clean → standardize

## Quick Reference Commands

```bash
# Data Pipeline Operations
make ingest cat=symptom-data          # Ingest data for a category
make classify cat=symptom-data        # Classify ingested data
make clean cat=symptom-data            # Clean data
make standardize cat=symptom-data      # Standardize data
make pipeline cat=symptom-data        # Run full pipeline

# Upload Operations
make upload cat=symptom-data file=path/to/file.json  # Upload a file

# Version Management
make version cat=symptom-data action=create type=minor summary="Description"
make version cat=symptom-data action=list
make version cat=symptom-data action=current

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
# Data ingestion (per category)
make ingest cat=symptom-data
make ingest cat=medication-info

# Classification
make classify cat=symptom-data

# Data cleaning
make clean cat=symptom-data

# Data standardization
make standardize cat=symptom-data

# Full pipeline (ingest → classify → clean → standardize)
make pipeline cat=symptom-data
```

### Upload Operations
```bash
# Upload single file
make upload cat=symptom-data file=path/to/file.json

# Upload via CLI tool
python scripts/upload_tool.py --category symptom-data --file path/to/file.json
python scripts/upload_tool.py --category symptom-data --directory path/to/dir --recursive
```

### Version Management
```bash
# Create new version
make version cat=symptom-data action=create type=minor summary="Description"

# List all versions
make version cat=symptom-data action=list

# Show current version
make version cat=symptom-data action=current

# Via Python script
python scripts/version_manager.py symptom-data --create minor --summary "Description"
python scripts/version_manager.py symptom-data --list
python scripts/version_manager.py symptom-data --current
```

## Core Architecture

### Data Pipeline Flow (4-Stage Pipeline)
The system follows a structured pipeline per dataset category:
1. **ingest_<category>**: Raw data ingestion with provenance tracking and metadata generation
2. **classify_<category>**: Automatic classification based on content, filename patterns, and configuration
3. **clean_<category>**: Data cleaning, normalization, duplicate removal, and PHI detection (optional)
4. **standardize_<category>**: Schema validation, field mapping, and data quality checks

### Classification System
Three-level classification structure:
- **Primary Type**: `structured`, `unstructured_text`, `semi_structured`
- **Secondary Type**: `medical_dictionaries`, `clinical_data`, `reference_data`, `medical_conversations`, `epidemiology_data`
- **Content Category**: Granular subcategories (16 total) - see `docs/MEDICAL_DATA_CLASSIFICATIONS.md`

### Directory Structure
```
data/                      # Processed data
├── <category>/           # symptom-data, medication-info, etc.
│   ├── raw/              # Raw ingested data
│   ├── cleaned/          # Cleaned data
│   ├── standardized/     # Standardized data
│   └── metadata/         # Metadata and versioning info
│       ├── meta.json     # Main metadata file
│       ├── classifications.json  # Classification results
│       └── versions.json # Version history

config/                    # Configuration
├── dataset_configs.yaml  # Dataset-specific configurations
└── config_loader.py      # Configuration loader utility

pipelines/                 # Data processing pipelines
├── base_ingestion.py     # Base ingestion class
├── classify_data.py      # Classification pipeline
├── ingest_<category>.py  # Category-specific ingestion
├── clean_<category>.py   # Data cleaning
└── standardize_<category>.py  # Data standardization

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
- `core.txt`: Essential dependencies (dotenv, pyyaml, click, rich, tqdm)
- `data.txt`: Data processing (pandas, numpy, pyarrow)
- `dev.txt`: Testing, linting, formatting tools
- `security.txt`: PHI detection, secrets scanning
- `cloud.txt`: Cloud storage (AWS, GCS, Azure) - optional

## Testing Strategy

### Test Execution
```bash
make test                 # Run all tests
pytest tests/ -v         # Verbose test output
```

## Project-Specific Patterns

### Data Versioning
- Semantic versioning (major.minor.patch) via `scripts/version_manager.py`
- Version metadata stored in `data/<category>/metadata/versions.json`
- Automatic version creation on ingestion/upload (configurable)

### Classification Workflow
- Automatic classification based on:
  - Filename patterns
  - File extensions
  - Content analysis (keyword matching)
  - Configuration overrides
- Results saved to `data/<category>/metadata/classifications.json`
- Classification summary added to main metadata file

### Working with Categories
When adding new healthcare categories:
1. Create ingestion pipeline: `pipelines/ingest_<category>.py`
2. Create cleaning pipeline: `pipelines/clean_<category>.py`
3. Create standardization pipeline: `pipelines/standardize_<category>.py`
4. Add configuration to `config/dataset_configs.yaml`
5. Update Makefile if needed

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
- Check metadata files in `data/<category>/metadata/` to understand data structure

# Novitas Data Processing Pipeline

This repository provides a focused data cleaning and processing pipeline for healthcare datasets. It ingests data from various sources, cleans and standardizes the structure, and outputs processed data in standardized formats.

> **Scope**: Multi-category dataset processing (e.g., _symptom-data_, _medication-info_, _provider-directory_, _epidemiology_) with configurable cleaning rules, schema validation, and data quality checks.

---

## Core Concepts

| Term                 | Meaning                                                                                                 |
| -------------------- | ------------------------------------------------------------------------------------------------------- |
| **Dataset Category** | Logical topic / domain such as `symptom-data`, `medication-info`, `provider-directory`, `epidemiology`. |
| **Data Version**     | Semantic version (major.minor.patch) tracked in metadata for reproducibility.                          |

Everything in the repo—paths, pipeline stages, configurations—references **category** and **data version** for end-to-end traceability.

---

## Repository Layout

```
novitas-data/
├── config/                    # Dataset configurations
│   ├── dataset_configs.yaml  # Configuration for each dataset category
│   └── config_loader.py      # Configuration loader utility
│
├── pipelines/                 # Data processing pipelines
│   ├── base_ingestion.py     # Base class for data ingestion
│   ├── ingest_<category>.py  # Category-specific ingestion
│   ├── clean_<category>.py   # Data cleaning pipeline
│   └── standardize_<category>.py  # Data standardization pipeline
│
├── data/                      # Processed data
│   └── <category>/
│       ├── raw/              # Raw ingested data
│       ├── cleaned/          # Cleaned data
│       └── standardized/     # Standardized data
│
├── scripts/                   # Utility scripts
│   └── phi_detector.py       # PHI detection utility
│
├── tests/                     # pytest unit & integration tests
├── docs/                      # Documentation
├── Makefile                   # Developer shortcuts
├── requirements/              # Python dependencies
└── .env.example              # Environment configuration template
```

---

## Pipeline Stages

| Stage                        | Description                                                                                  | Output                                |
| ---------------------------- | -------------------------------------------------------------------------------------------- | ------------------------------------- |
| **ingest\_<category>**       | Load data from various sources (CSV, JSON, Parquet, Excel, PDF, API), save under `data/<cat>/raw/`; write provenance metadata. | Raw data + `meta.json`                |
| **clean\_<category>**        | Clean and normalize data: text normalization, duplicate removal, missing value handling, optional PHI detection. | Cleaned data in `data/<cat>/cleaned/` |
| **standardize\_<category>**  | Apply schema validation, field mapping, and data quality checks. Output in standardized format (JSONL, Parquet, CSV). | Standardized data in `data/<cat>/standardized/` |

---

## Features

### Data Ingestion
- **Multiple Format Support**: CSV, JSON, Parquet, Excel, PDF, API endpoints
- **Base Ingestion Class**: Reusable base class for common functionality
- **Metadata Tracking**: Automatic metadata generation for ingested data

### Data Cleaning
- **Text Normalization**: Whitespace normalization, control character removal
- **Duplicate Detection**: Automatic duplicate record removal
- **Missing Value Handling**: Configurable strategies for missing data
- **PHI Detection**: Optional PHI pattern detection for healthcare data

### Data Standardization
- **Schema Validation**: Validate data against defined schemas
- **Field Mapping**: Transform field names to standardized format
- **Data Quality Checks**: Comprehensive quality reporting
- **Multiple Output Formats**: JSONL, Parquet, CSV

### Configuration Management
- **YAML-based Configuration**: Easy-to-edit configuration files
- **Per-Dataset Configuration**: Category-specific settings
- **Configurable Rules**: Customizable cleaning and standardization rules

---

## Quick Start

### Prerequisites

- Python 3.11+
- Git

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd novitas-data

# Install all dependencies including cloud storage (required for S3)
pip install -r requirements/core.txt -r requirements/data.txt -r requirements/cloud.txt

# Or install everything:
pip install -r requirements/all.txt
```

**Note**: This pipeline uses AWS S3 for data storage. You must configure AWS credentials and S3 buckets before running the pipeline. See [AWS S3 Setup Guide](docs/AWS_S3_SETUP.md) for complete setup instructions.

### Basic Usage

```bash
# Ingest data for a category
make ingest cat=symptom-data

# Clean ingested data
make clean cat=symptom-data

# Standardize cleaned data
make standardize cat=symptom-data

# Run full pipeline (ingest → classify → clean → standardize)
make pipeline cat=symptom-data
```

### Configuration

1. **Set up AWS S3** (Required):
   - Follow the [AWS S3 Setup Guide](docs/AWS_S3_SETUP.md) to create AWS account and S3 buckets
   - Create two S3 buckets: one for raw data and one for processed data

2. **Configure environment variables**:
   ```bash
   cp env.example .env
   # Edit .env and add your AWS credentials and bucket names:
   # AWS_ACCESS_KEY_ID=your-access-key-id
   # AWS_SECRET_ACCESS_KEY=your-secret-access-key
   # AWS_REGION=us-east-1
   # AWS_S3_RAW_BUCKET=your-raw-bucket-name
   # AWS_S3_PROCESSED_BUCKET=your-processed-bucket-name
   ```

3. **Configure dataset processing** in `config/dataset_configs.yaml`:
   ```yaml
   datasets:
     symptom-data:
       cleaning:
         rules:
           remove_duplicates: true
           enable_phi_detection: false
       standardization:
         schema:
           symptom_name:
             type: str
             required: true
       output:
         format: jsonl
   ```

---

## Available Commands

```bash
# Installation (for local development)
make install          # Install core + data dependencies (recommended)
make install-core    # Install core dependencies only
make install-data    # Install data processing dependencies
make install-dev     # Install development tools (optional)
make install-cloud   # Install cloud storage libraries (optional)
make install-security # Install security tools (optional)

# Data Pipeline
make ingest cat=<category>      # Ingest data for a category
make clean cat=<category>        # Clean data for a category
make standardize cat=<category>  # Standardize data for a category
make pipeline cat=<category>     # Run full pipeline

# Development
make test                # Run tests
make lint                # Run linting
make format              # Format code
make clean-cache         # Clean cache and temporary files
```

---

## Documentation

- [AWS S3 Setup Guide](docs/AWS_S3_SETUP.md) - **Start here**: Complete guide to setting up AWS account and S3 buckets
- [Data Ingestion Tutorial](docs/DATA_INGESTION_TUTORIAL.md) - Guide to ingesting data from various sources
- [Data Cleaning Guide](docs/DATA_CLEANING_GUIDE.md) - Data cleaning pipeline documentation
- [Data Standardization Guide](docs/DATA_STANDARDIZATION_GUIDE.md) - Schema validation and standardization

---

## Project Structure

### Configuration

- `config/dataset_configs.yaml` - Dataset-specific configurations
- `config/config_loader.py` - Configuration loader utility

### Pipelines

- `pipelines/base_ingestion.py` - Base ingestion class
- `pipelines/ingest_<category>.py` - Category-specific ingestion
- `pipelines/clean_<category>.py` - Data cleaning
- `pipelines/standardize_<category>.py` - Data standardization

### Data Storage

All data is stored in AWS S3 buckets:
- **Raw data**: Stored in `s3://<raw-bucket>/<category>/raw/`
- **Processed data**: Stored in `s3://<processed-bucket>/<category>/cleaned/` and `standardized/`
- **Metadata**: Stored in `s3://<processed-bucket>/<category>/metadata/`

The local `data/` directory is only used for temporary operations if needed.

---

## Security & Compliance

- **PHI Detection**: Optional PHI pattern detection using `scripts/phi_detector.py`
- **Data Validation**: Schema validation ensures data quality
- **Audit Logging**: Metadata tracking for data provenance

---

## Development

### Running Tests

```bash
make test
```

### Code Quality

```bash
make lint    # Run linting
make format  # Format code
```

### Adding a New Dataset Category

1. Create ingestion pipeline: `pipelines/ingest_<category>.py`
2. Create cleaning pipeline: `pipelines/clean_<category>.py`
3. Create standardization pipeline: `pipelines/standardize_<category>.py`
4. Add configuration to `config/dataset_configs.yaml`
5. Add pipeline scripts to `pipelines/`

---

## Requirements

- **Core**: python-dotenv, pyyaml, click, rich, tqdm
- **Data Processing**: pandas, numpy, pyarrow
- **File Formats**: openpyxl, pdfplumber, requests
- **Validation**: jsonschema, pydantic
- **Data Versioning**: Semantic versioning via version_manager.py

See `requirements/` directory for detailed dependency lists.

---

## License

[Add your license information here]

---

_Author: Novitas Engineering_

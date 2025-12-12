# Novitas Data Processing Pipeline

This repository provides a focused data cleaning and processing pipeline for healthcare datasets. It ingests data from various sources, cleans and standardizes the structure, and outputs processed data in standardized formats.

> **Scope**: Multi-category dataset processing (e.g., _symptom-data_, _medication-info_, _provider-directory_, _epidemiology_) with configurable cleaning rules, schema validation, and data quality checks.

---

## Core Concepts

| Term                 | Meaning                                                                                                 |
| -------------------- | ------------------------------------------------------------------------------------------------------- |
| **Dataset Category** | Logical topic / domain such as `symptom-data`, `medication-info`, `provider-directory`, `epidemiology`. |
| **Data Version**     | Frozen snapshot of all inputs tracked with DVC for reproducibility.                                     |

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
├── data/                      # Processed data (DVC-tracked)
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
├── dvc.yaml                   # DVC pipeline orchestration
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
- DVC (for data versioning)
- Git

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd novitas-data

# Install dependencies
pip install -r requirements/all.txt

# Initialize DVC (if not already initialized)
dvc init
```

### Basic Usage

```bash
# Ingest data for a category
make ingest cat=symptom-data

# Clean ingested data
make clean cat=symptom-data

# Standardize cleaned data
make standardize cat=symptom-data

# Run full pipeline (ingest → clean → standardize)
make pipeline cat=symptom-data

# Or use DVC directly
dvc repro standardize_symptom-data
```

### Configuration

1. Copy `.env.example` to `.env` and configure:
   ```bash
   cp .env.example .env
   # Edit .env with your settings
   ```

2. Configure dataset processing in `config/dataset_configs.yaml`:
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
# Installation
make install          # Install all dependencies
make install-core    # Install core dependencies only
make install-data    # Install data processing dependencies
make install-dev     # Install development tools

# Data Pipeline
make ingest cat=<category>      # Ingest data for a category
make clean cat=<category>        # Clean data for a category
make standardize cat=<category>  # Standardize data for a category
make pipeline cat=<category>     # Run full pipeline

# DVC Operations
make repro stage=<stage>  # Run specific DVC stage
dvc pull                 # Pull data from remote
dvc push                 # Push data to remote
dvc status               # Check pipeline status

# Development
make test                # Run tests
make lint                # Run linting
make format              # Format code
make clean-cache         # Clean cache and temporary files
```

---

## Data Versioning with DVC

This project uses DVC (Data Version Control) for tracking data versions and pipeline reproducibility.

### Basic DVC Commands

```bash
# Check pipeline status
dvc status

# Reproduce a specific stage
dvc repro ingest_symptom-data

# Pull data from remote storage
dvc pull

# Push data to remote storage
dvc push
```

For more information, see [docs/DVC_EXPLANATION.md](docs/DVC_EXPLANATION.md).

---

## Documentation

- [Data Ingestion Tutorial](docs/DATA_INGESTION_TUTORIAL.md) - Guide to ingesting data from various sources
- [DVC Explanation](docs/DVC_EXPLANATION.md) - Understanding data versioning with DVC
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

### Data

- `data/<category>/raw/` - Raw ingested data
- `data/<category>/cleaned/` - Cleaned data
- `data/<category>/standardized/` - Standardized output data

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
5. Add DVC stages to `dvc.yaml`

---

## Requirements

- **Core**: python-dotenv, pyyaml, click, rich, tqdm
- **Data Processing**: pandas, numpy, pyarrow
- **File Formats**: openpyxl, pdfplumber, requests
- **Validation**: jsonschema, pydantic
- **Data Versioning**: dvc (dvc-s3 optional for S3 remote)

See `requirements/` directory for detailed dependency lists.

---

## License

[Add your license information here]

---

_Author: Novitas Engineering_

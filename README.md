# Novitas Data Processing Pipeline

This repository provides a focused data cleaning and processing pipeline for healthcare datasets. It ingests data from various sources, cleans and standardizes the structure, and outputs processed data in standardized formats.

> **Scope**: Multi-category dataset processing (e.g., _medical-dictionaries_, _clinical-data_, _reference-data_, _medical-conversations_, _epidemiology-data_) with configurable cleaning rules, schema validation, and data quality checks.

---

## Core Concepts

| Term                 | Meaning                                                                                                 |
| -------------------- | ------------------------------------------------------------------------------------------------------- |
| **Dataset Category** | Logical topic / domain such as `medical-dictionaries`, `clinical-data`, `reference-data`, `medical-conversations`, `epidemiology-data`. |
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
│   ├── ingest_data.py        # Generic data ingestion pipeline
│   ├── classify_data.py      # Data classification pipeline
│   ├── clean_data.py         # Generic data cleaning pipeline
│   └── standardize_data.py   # Generic data standardization pipeline
│
├── data/                      # Local data (optional, for temporary operations)
│   └── <category>/           # Note: Actual data is stored in S3
│       ├── raw/              # Temporary raw data (if needed)
│       ├── cleaned/          # Temporary cleaned data (if needed)
│       └── standardized/     # Temporary standardized data (if needed)
│
├── scripts/                   # Utility scripts
│   ├── phi_detector.py       # PHI detection utility
│   ├── upload_tool.py        # CLI tool for uploading files
│   └── version_manager.py   # Dataset version management
│
├── web/                       # Web interface
│   ├── app.py                # Flask web application
│   ├── run.py                # Web server startup script
│   ├── templates/            # HTML templates
│   └── static/               # CSS and JavaScript files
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
| **ingest**                   | Load data from various sources (CSV, JSON, Parquet, Excel, PDF, API), save to S3 raw bucket; write provenance metadata. | Raw data in S3 + `meta.json`         |
| **classify**                 | Automatically classify data based on content, filename patterns, and configuration. | Classification metadata in S3         |
| **clean**                    | Clean and normalize data: text normalization, duplicate removal, missing value handling, optional PHI detection. | Cleaned data in S3                    |
| **standardize**              | Apply schema validation, field mapping, and data quality checks. Output in standardized format (JSONL, Parquet, CSV). | Standardized data in S3               |

---

## Features

### Data Ingestion
- **Multiple Format Support**: CSV, JSON, Parquet, Excel, PDF, API endpoints
- **Base Ingestion Class**: Reusable base class for common functionality
- **Metadata Tracking**: Automatic metadata generation for ingested data
- **S3 Storage**: All data stored in AWS S3 buckets (raw and processed)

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
- **Automatic Config Loading**: Pipelines automatically load settings from `dataset_configs.yaml`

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

The pipeline supports all five dataset categories. Examples:

```bash
# Ingest data for a category
make ingest cat=medical-dictionaries
make ingest cat=clinical-data
make ingest cat=reference-data
make ingest cat=medical-conversations
make ingest cat=epidemiology-data

# Clean ingested data
make clean cat=clinical-data

# Standardize cleaned data
make standardize cat=medical-dictionaries

# Run full pipeline (ingest → classify → clean → standardize)
make pipeline cat=reference-data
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
   # AWS_S3_CURATED_BUCKET=your-processed-bucket-name
   ```

3. **Configure dataset processing** in `config/dataset_configs.yaml`:
   
   All five categories are pre-configured:
   - `medical-dictionaries` - Medical dictionaries, terminology, and coding systems
   - `clinical-data` - Patient clinical information and documentation
   - `reference-data` - Clinical guidelines, protocols, and research literature
   - `medical-conversations` - Dialogue and communication records
   - `epidemiology-data` - Population health and epidemiological data
   
   Example configuration for a category:
   ```yaml
   datasets:
     clinical-data:
       cleaning:
         rules:
           remove_duplicates: true
           enable_phi_detection: true  # Required for clinical data
       standardization:
         schema:
           patient_id:
             type: str
             required: false
       output:
         format: jsonl
   ```

---

## Available Commands

```bash
# Installation (for local development)
make install          # Install core + data + cloud dependencies (recommended)
# Or install manually:
# pip install -r requirements/core.txt -r requirements/data.txt -r requirements/cloud.txt
# pip install -r requirements/dev.txt  # Optional: for development tools

# Data Pipeline
make ingest cat=<category>      # Ingest data for a category
make classify cat=<category>    # Classify ingested data
make clean cat=<category>       # Clean data for a category
make standardize cat=<category> # Standardize data for a category
make pipeline cat=<category>    # Run full pipeline (ingest → classify → clean → standardize)
make upload cat=<category> file=<path>  # Upload a file directly

# Web Interface
make web                 # Start web interface server

# Development
make test                # Run tests
make lint                # Run linting
make format              # Format code
make clean-cache         # Clean cache and temporary files
```

---

## Web Interface

The web interface provides a user-friendly way to interact with the data pipeline through a browser.

### Starting the Web Interface

```bash
# Using Makefile (recommended)
make web

# Or using the startup script directly
python web/run.py

# Or with custom port
FLASK_PORT=8080 python web/run.py
```

The web interface will be available at `http://localhost:5001` (or the port specified by `FLASK_PORT`).

### Features

The web interface provides three main features:

1. **File Upload** (`/`)
   - Upload files to S3 raw bucket
   - Select dataset category
   - Automatic validation and classification
   - Real-time upload progress and feedback

2. **Raw Bucket View** (`/raw-bucket`)
   - View all files in the raw S3 bucket
   - Search and filter files
   - Display file metadata (size, last modified)
   - Refresh to get latest files

3. **Curated Bucket View** (`/curated-bucket`)
   - View all files in the processed/curated S3 bucket
   - Search and filter files
   - Display file metadata
   - Refresh to get latest files

### Web Interface API Endpoints

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/` | GET | Main page with upload form |
| `/upload` | POST | Upload file to S3 raw bucket |
| `/raw-bucket` | GET | Page displaying raw bucket contents |
| `/curated-bucket` | GET | Page displaying curated bucket contents |
| `/api/raw-bucket` | GET | API endpoint for raw bucket file list |
| `/api/curated-bucket` | GET | API endpoint for curated bucket file list |
| `/api/categories` | GET | List available dataset categories |
| `/api/health` | GET | Health check endpoint |

### Web Interface Configuration

The web interface uses the same environment variables as the CLI tools. See [Configuration](#configuration) section for details.

Additional Flask-specific environment variables (optional):
- `FLASK_PORT`: Port to run the web server on (default: 5001)
- `FLASK_HOST`: Host to bind to (default: 0.0.0.0)
- `FLASK_ENV`: Environment mode (`development` or `production`)
- `DEBUG`: Enable debug mode (default: false)

### Requirements

To use the web interface, install the web dependencies:

```bash
pip install -r requirements/web.txt
# Or install all dependencies:
pip install -r requirements/all.txt
```

---

## Documentation

- [Web Interface User Guide](docs/WEB_INTERFACE_USER_GUIDE.md) - **Web Interface**: Complete user guide for the web interface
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
- `pipelines/ingest_data.py` - Generic ingestion pipeline (works with any category)
- `pipelines/classify_data.py` - Data classification pipeline
- `pipelines/clean_data.py` - Generic cleaning pipeline (works with any category)
- `pipelines/standardize_data.py` - Generic standardization pipeline (works with any category)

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

### Supported Dataset Categories

The system comes pre-configured with five dataset categories:

1. **medical-dictionaries** - Medical dictionaries, terminology, and coding systems (ICD-10/11, SNOMED CT, RxNorm, CPT, HCPCS, LOINC, NDC)
2. **clinical-data** - Patient clinical information, measurements, and documentation (lab results, vital signs, diagnostic codes, clinical notes)
3. **reference-data** - Clinical guidelines, protocols, reference information, educational content, and research literature
4. **medical-conversations** - Dialogue and communication records (patient-provider dialogues, telemedicine transcripts, consultations)
5. **epidemiology-data** - Population health and epidemiological data (disease surveillance, public health reports, population statistics)

All categories are configured in `config/dataset_configs.yaml` and ready to use. The pipelines are generic and work with any category:

```bash
# Works with all categories
make ingest cat=<category>
make classify cat=<category>
make clean cat=<category>
make standardize cat=<category>
make pipeline cat=<category>
```

### Adding a New Dataset Category (Optional)

To add a new dataset category beyond the five pre-configured ones:

1. Add configuration to `config/dataset_configs.yaml` following the existing pattern
2. Use the existing generic pipelines - they work with any category
3. (Optional) For custom ingestion logic, extend `BaseIngestionPipeline` in a new file or modify `ingest_data.py`

---

## Requirements

- **Core**: python-dotenv, pyyaml, click
- **Data Processing**: pandas, numpy, pyarrow
- **File Formats**: openpyxl (required for Excel), pdfplumber (optional for PDF), requests (optional for API)
- **Cloud Storage**: boto3 (AWS S3)
- **Data Versioning**: Semantic versioning via version_manager.py

See `requirements/` directory for detailed dependency lists.

---

## License

[Add your license information here]

---

_Author: Novitas Engineering_

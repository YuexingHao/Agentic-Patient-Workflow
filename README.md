# Novitas Data Processing Pipeline

This repository provides an AI-powered data extraction and processing system for healthcare datasets. Files are uploaded to S3, processed with AI extraction, and stored in MongoDB for review and analysis.

> **Scope**: Multi-category dataset processing (e.g., _medical-dictionaries_, _clinical-data_, _reference-data_, _medical-conversations_, _epidemiology-data_) with AI-powered extraction, MongoDB storage, and data quality validation.

---

## Core Concepts

| Term                 | Meaning                                                                                                 |
| -------------------- | ------------------------------------------------------------------------------------------------------- |
| **Dataset Category** | Logical topic / domain such as `medical-dictionaries`, `clinical-data`, `reference-data`, `medical-conversations`, `epidemiology-data`. |
| **Data Version**     | Semantic version (major.minor.patch) tracked in metadata for reproducibility.                          |

Everything in the repo—paths, configurations, MongoDB collections—references **category** for end-to-end traceability. Processed data is stored in MongoDB with full classification and metadata.

---

## Repository Layout

```
novitas-data/
├── config/                    # Dataset configurations
│   ├── dataset_configs.yaml  # Configuration for each dataset category
│   └── config_loader.py      # Configuration loader utility
│
├── pipelines/                 # Data processing pipelines
│   └── ai_extraction.py      # AI-powered extraction pipeline (S3 raw → AI → MongoDB)
│
├── utils/                     # Utility modules
│   ├── s3_storage.py         # S3 storage operations (single raw bucket)
│   ├── mongodb_storage.py    # MongoDB storage operations
│   ├── ai_extractor.py       # OpenAI integration
│   └── data_quality.py       # Validation, deduplication, review helpers
│
├── config/                    # Configuration
│   ├── mongodb_schemas.py    # MongoDB schema definitions
│   └── ai_prompts.py         # AI prompt templates
│
├── scripts/                   # Utility scripts
│   ├── phi_detector.py       # PHI detection utility (manual use)
│   ├── upload_tool.py        # CLI tool for uploading files to the raw bucket
│   └── version_manager.py   # Dataset version metadata (stored in S3)
│
├── web/                       # Web interface
│   ├── app.py                # Flask web application
│   ├── run.py                # Web server startup script
│   ├── templates/            # HTML templates
│   └── static/               # CSS and JavaScript files
│
├── docs/                      # Documentation
├── Makefile                   # Developer shortcuts
├── requirements/              # Python dependencies
└── .env.example              # Environment configuration template
```

---

## Workflow

| Stage                        | Description                                                                                  | Output                                |
| ---------------------------- | -------------------------------------------------------------------------------------------- | ------------------------------------- |
| **Upload**                   | Upload files to S3 raw bucket via web interface or CLI. Files are validated but not processed. | Raw files in S3                       |
| **Process**                  | Manually trigger AI extraction via web interface. AI extracts and classifies each data item. | Structured data items in MongoDB      |
| **Review**                   | Review, approve, or reject processed data items. Add comments and edit data. | Reviewed data in MongoDB              |

---

## Features

### AI-Powered Extraction
- **Intelligent Extraction**: Uses OpenAI GPT-4 to extract structured data from files
- **Item-Level Classification**: Each data item is classified with primary type, secondary type, and content category
- **Multiple File Formats**: Supports PDF, JSON, CSV, TXT, DOCX
- **Automatic Structuring**: Data is automatically structured according to MongoDB schemas

### Data Quality & Validation
- **Schema Validation**: Validates extracted data against detailed MongoDB schemas
- **Duplicate Detection**: Fuzzy matching to identify potential duplicates
- **Error Tracking**: Validation errors stored for review
- **Review Workflow**: Approve, reject, or edit processed data items

### Storage & Review
- **S3 Raw Bucket**: Stores uploaded files only
- **MongoDB**: Stores all processed and structured data (one collection per category)
- **Review Interface**: Web-based interface for reviewing and managing processed data
- **Export**: Export processed data as CSV or JSON

### Configuration Management
- **MongoDB Schemas**: Detailed schemas for each category and content type
- **AI Prompts**: Category-specific prompt templates for optimal extraction
- **YAML Configuration**: Dataset-specific settings in `dataset_configs.yaml`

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

**Note**: This system requires:
- AWS S3 for raw file storage (see `env.example` for configuration)
- MongoDB for processed data storage (see `docs/MONGODB_SCRIPTS_GUIDE.md` for scripts that manage collections)
- OpenAI API key for AI extraction (see `docs/OPENAI_SETUP_GUIDE.md`)

### Basic Usage

1. **Upload files** via web interface or CLI:
   ```bash
   make upload cat=medical-dictionaries file=path/to/file.json
   ```

2. **Start web interface**:
   ```bash
   make web
   ```

3. **Process files** via web interface:
   - Go to Raw Bucket page
   - Click "Process" button next to file
   - Wait for AI extraction to complete

4. **Review processed data**:
   - Go to Processed Data page
   - Filter, search, and review extracted items
   - Approve, reject, or edit items as needed
   - Export data as CSV or JSON
```

### Configuration

1. **Set up AWS S3** (Required):
   - Create and configure a single S3 bucket for raw data (referenced by `AWS_S3_RAW_BUCKET` in `.env`)

2. **Configure environment variables**:
   ```bash
   cp env.example .env
   # Edit .env and add your AWS credentials and bucket names:
   # AWS_ACCESS_KEY_ID=your-access-key-id
   # AWS_SECRET_ACCESS_KEY=your-secret-access-key
   # AWS_REGION=us-east-1
   # AWS_S3_RAW_BUCKET=your-raw-bucket-name
   # MONGODB_CONNECTION_STRING=mongodb://localhost:27017
   # MONGODB_DATABASE_NAME=novitas_data
   # OPENAI_API_KEY=your-openai-api-key
   ```

3. **Configure dataset processing** in `config/dataset_configs.yaml`:
   
   All five categories are pre-configured for the current AI+Mongo pipeline:
   - `medical-dictionaries` - Medical dictionaries, terminology, and coding systems
   - `clinical-data` - Patient clinical information and documentation
   - `reference-data` - Clinical guidelines, protocols, and research literature
   - `medical-conversations` - Dialogue and communication records
   - `epidemiology-data` - Population health and epidemiological data
   
   Example configuration snippet for a category (note: the `cleaning` /
   `standardization` sections are **legacy** and kept for reference only;
   the active pipeline just uses S3 raw files + MongoDB schemas):
   ```yaml
   datasets:
     clinical-data:
       # Note: Legacy cleaning/standardization configs kept for reference but not used in new workflow
       cleaning:
         rules:
           remove_duplicates: true
           enable_phi_detection: true  # Required for clinical data
       standardization:
         schema:
           patient_id:
             type: str
             required: false
       # legacy output section – the active pipeline stores processed data in MongoDB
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

# Upload & Processing
make upload cat=<category> file=<path>  # Upload a file to S3
make web                                 # Start web interface

# Web Interface
make web                 # Start web interface server
    
# Development (optional)
# Add tests under a tests/ directory, then:
# make test              # Run tests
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

3. **Processed Data View** (`/processed-data`)
   - View all processed data items from MongoDB
   - Filter by category, type, and content category
   - Search across data fields
   - Review, approve, or reject items
   - Export data as CSV or JSON

### Web Interface API Endpoints

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/` | GET | Main page with upload form |
| `/upload` | POST | Upload file to S3 raw bucket |
| `/raw-bucket` | GET | Page displaying raw bucket contents |
| `/processed-data` | GET | Page displaying processed data from MongoDB |
| `/api/raw-bucket` | GET | API endpoint for raw bucket file list |
| `/api/processed-data` | GET | API endpoint for processed data with pagination and filters |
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
- [MongoDB Setup Guide](docs/MONGODB_SETUP_GUIDE.md) - MongoDB installation and configuration
- [OpenAI Setup Guide](docs/OPENAI_SETUP_GUIDE.md) - OpenAI API setup and configuration
- [Data Standardization Guide](docs/DATA_STANDARDIZATION_GUIDE.md) - Schema validation and standardization

---

## Project Structure

### Configuration

- `config/dataset_configs.yaml` - Dataset-specific configurations
- `config/config_loader.py` - Configuration loader utility

### Pipelines

- `pipelines/ai_extraction.py` - AI-powered extraction pipeline

### Data Storage

All data is stored in AWS S3 buckets:
- **Raw data**: Stored in `s3://<raw-bucket>/<category>/raw/`
- **Processed data**: Stored in MongoDB collections (one per category)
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

All categories are configured in `config/dataset_configs.yaml` and ready to use. Upload and process files for any category:

```bash
# Upload files (works with all categories)
make upload cat=<category> file=<path>

# Process via web interface
make web
# Then use the web interface to process files with AI extraction
```

### Adding a New Dataset Category (Optional)

To add a new dataset category beyond the five pre-configured ones:

1. Add configuration to `config/dataset_configs.yaml` following the existing pattern
2. Upload files via web interface or CLI
3. Process files using the AI extraction pipeline via web interface
4. Review and manage processed data in MongoDB via web interface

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

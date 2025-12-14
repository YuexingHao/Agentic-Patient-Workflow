# Data Ingestion Tutorial

This tutorial explains how to ingest data from various sources into the Novitas data processing pipeline.

## Overview

The ingestion pipeline loads data from multiple sources and formats, saves it to the raw data directory, and creates metadata for tracking. The pipeline supports CSV, JSON, Parquet, Excel, PDF files, and API endpoints.

## Pipeline Flow

```
Data Source → Ingestion Pipeline → Raw Data (data/<category>/raw/) + Metadata
```

## Supported Data Sources

### File Formats
- **CSV**: Comma-separated values
- **JSON**: JavaScript Object Notation
- **Parquet**: Columnar storage format
- **Excel**: .xlsx files
- **PDF**: Text extraction from PDF documents

### API Endpoints
- REST APIs returning JSON
- Requires `requests` library

## Step 1: Understand the Data Architecture

The repository handles **multiple healthcare data categories**:

- **medical-dictionaries** - Medical dictionaries, terminology, and coding systems (ICD-10/11, SNOMED CT, RxNorm, CPT, HCPCS, LOINC, NDC)
- **clinical-data** - Patient clinical information, measurements, and documentation
- **reference-data** - Clinical guidelines, protocols, reference information, educational content, and research literature
- **medical-conversations** - Dialogue and communication records
- **epidemiology-data** - Population health and epidemiological data
- **medication-info** - Drug information, dosages, interactions
- **provider-directory** - Doctor/hospital information, specialties
- **epidemiology** - Public health data, disease patterns

Each category follows the same pipeline: **Ingest → Clean → Standardize**

## Step 2: Choose Your Data Sources

### Free/Public Sources

- **Medication Data**: FDA drug database, RxNorm, DrugBank
- **Medical Dictionaries**: ICD-10/11 codes, SNOMED CT, RxNorm, medical terminology
- **Clinical Data**: Lab results, vital signs, diagnostic codes, clinical notes
- **Reference Data**: Clinical guidelines, treatment protocols, research papers
- **Provider Data**: CMS provider data, NPI registry
- **Epidemiology**: CDC data, WHO statistics, public health reports

### Proprietary Sources

- **Medical Literature**: UpToDate, ClinicalKey, medical journals
- **EHR Data**: De-identified patient records (requires HIPAA compliance)
- **Insurance Claims**: Anonymized claims data
- **Clinical Trials**: Trial results and protocols

## Step 3: Create Your First Data Pipeline

### A. Choose a Category

All five categories are pre-configured and ready to use:
- **medical-dictionaries** - Medical dictionaries, terminology, and coding systems
- **clinical-data** - Patient clinical information and documentation  
- **reference-data** - Clinical guidelines, protocols, and research literature
- **medical-conversations** - Dialogue and communication records
- **epidemiology-data** - Population health and epidemiological data

For this tutorial, we'll use **clinical-data** as an example, but the same process works for all categories.

### B. Create the Ingestion Script

You can extend `BaseIngestionPipeline` in `pipelines/ingest_data.py` or create a category-specific implementation:

```python
from pipelines.base_ingestion import BaseIngestionPipeline
from typing import Dict

class YourCategoryIngestionPipeline(BaseIngestionPipeline):
    """Pipeline for ingesting your category data."""
    
    def __init__(self, output_directory: str = "data"):
        super().__init__(category="your-category", output_directory=output_directory)
    
    def ingest(self) -> Dict[str, str]:
        """Perform the actual data ingestion."""
        ingested_files = {}
        
        # Example: Load from CSV
        df = self.load_csv("path/to/data.csv")
        file_path = self.save_data(df, "data.csv", format="csv")
        ingested_files["csv_source"] = str(file_path)
        
        # Example: Load from JSON
        data = self.load_json("path/to/data.json")
        file_path = self.save_data(data, "data.json", format="json")
        ingested_files["json_source"] = str(file_path)
        
        # Example: Load from API
        api_data = self.load_from_api("https://api.example.com/data")
        file_path = self.save_data(api_data, "api_data.json", format="json")
        ingested_files["api_source"] = str(file_path)
        
        return ingested_files
```

### C. Define Your Data Schema

Decide what fields you need. This will be used in the standardization stage:

```json
{
  "field_name": "string",
  "description": "text",
  "category": "string"
}
```

### D. Add Configuration

Add your category to `config/dataset_configs.yaml`:

```yaml
datasets:
  your-category:
    description: "Description of your dataset"
    source:
      type: csv  # or json, parquet, excel, pdf, api
      path: data/your-category/raw
    cleaning:
      enabled: true
      rules:
        remove_duplicates: true
    standardization:
      enabled: true
      schema:
        field_name:
          type: str
          required: true
    output:
      format: jsonl
      path: data/your-category/standardized
```

### E. Run the Pipeline

Run the ingestion pipeline using the Makefile:

```bash
make ingest cat=your-category
```

Or run directly:

```bash
python pipelines/ingest_data.py your-category
```

## Step 4: Running the Ingestion Pipeline

### Using Make

```bash
make ingest cat=your-category
```

### Using Python Directly

```python
from pipelines.ingest_data import GenericIngestionPipeline

pipeline = GenericIngestionPipeline(category="your-category")
pipeline.run()
```

## Step 5: Verify Ingestion

Check the output:

```bash
# List ingested files
ls -la data/your-category/raw/

# Check metadata
cat data/your-category/meta.json
```

The metadata file contains:
- Ingestion date
- Pipeline version
- Data sources
- File paths
- Description

## BaseIngestionPipeline Methods

The base class provides methods for loading different data formats:

### Loading Data

```python
# CSV
df = self.load_csv("data.csv")

# JSON
data = self.load_json("data.json")

# Parquet
df = self.load_parquet("data.parquet")

# Excel
df = self.load_excel("data.xlsx", sheet_name="Sheet1")

# PDF (text extraction)
text = self.load_pdf("document.pdf")

# API
data = self.load_from_api("https://api.example.com/data", headers={"Authorization": "Bearer token"})
```

### Saving Data

```python
# Save as JSON
file_path = self.save_data(data, "output.json", format="json")

# Save as CSV (requires DataFrame)
file_path = self.save_data(df, "output.csv", format="csv")

# Save as Parquet (requires DataFrame)
file_path = self.save_data(df, "output.parquet", format="parquet")

# Save as text
file_path = self.save_data(text, "output.txt", format="txt")
```

## Example: Ingesting from Multiple Sources

```python
def ingest(self) -> Dict[str, str]:
    """Ingest from multiple sources."""
    ingested_files = {}
    
    # 1. Load from CSV file
    df = self.load_csv("external_data/medications.csv")
    ingested_files["csv"] = str(self.save_data(df, "medications.csv", format="csv"))
    
    # 2. Load from JSON API
    api_data = self.load_from_api(
        "https://api.fda.gov/drug/label.json",
        headers={"Accept": "application/json"}
    )
    ingested_files["api"] = str(self.save_data(api_data, "fda_labels.json", format="json"))
    
    # 3. Load from Excel
    df = self.load_excel("external_data/clinical_trials.xlsx", sheet_name="Trials")
    ingested_files["excel"] = str(self.save_data(df, "trials.csv", format="csv"))
    
    # 4. Extract text from PDF
    text = self.load_pdf("external_data/guidelines.pdf")
    ingested_files["pdf"] = str(self.save_data(text, "guidelines.txt", format="txt"))
    
    return ingested_files
```

## Best Practices

1. **Organize by Category**: Keep data organized by category in separate directories
2. **Track Sources**: Always include source information in metadata
3. **Handle Errors**: Implement error handling for API calls and file operations
4. **Validate Data**: Check data quality during ingestion when possible
5. **Version Control**: Use version_manager.py to track data versions
6. **Document Sources**: Document where data comes from and any licenses/restrictions

## Troubleshooting

### Issue: File not found
- Check file paths are correct
- Verify files exist before loading
- Use absolute paths if relative paths fail

### Issue: API request fails
- Check API endpoint URL
- Verify authentication headers
- Handle rate limiting
- Check network connectivity

### Issue: PDF extraction fails
- Ensure `pdfplumber` is installed: `pip install pdfplumber`
- Check PDF is not encrypted
- Verify PDF contains extractable text

### Issue: Excel loading fails
- Ensure `openpyxl` is installed: `pip install openpyxl`
- Check sheet name exists
- Verify file format is .xlsx

## Next Steps

After ingestion:
1. **Clean the data**: See [Data Cleaning Guide](DATA_CLEANING_GUIDE.md)
2. **Standardize the data**: See [Data Standardization Guide](DATA_STANDARDIZATION_GUIDE.md)
3. **Review metadata**: Check `meta.json` for ingestion details

## Configuration Reference

See `config/dataset_configs.yaml` for configuration options and examples.

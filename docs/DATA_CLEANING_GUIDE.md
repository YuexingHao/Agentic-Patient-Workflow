# Data Cleaning Guide

This guide explains how to use the data cleaning pipeline to clean and normalize healthcare datasets.

## Overview

The data cleaning pipeline (`pipelines/clean_data.py`) processes raw ingested data and produces cleaned data ready for standardization. It removes duplicates, normalizes text, handles missing values, and optionally detects PHI patterns.

## Pipeline Flow

```
Raw Data (data/<category>/raw/) 
  → Cleaning Pipeline 
  → Cleaned Data (data/<category>/cleaned/)
```

## Features

### Text Normalization
- Removes extra whitespace
- Normalizes whitespace characters
- Removes control characters
- Handles non-string values gracefully

### Duplicate Detection
- Identifies duplicate records based on content
- Removes duplicates while preserving source file information
- Reports number of duplicates removed

### Missing Value Handling
- Configurable strategies:
  - `none`: Keep as None/null
  - `empty_string`: Replace with empty string
  - `remove`: Remove records with missing values

### PHI Detection (Optional)
- Detects Protected Health Information patterns:
  - Social Security Numbers (SSN)
  - Medical Record Numbers (MRN)
  - Patient IDs
  - Credit Card Numbers
- Logs warnings when PHI patterns are detected
- Requires `scripts/phi_detector.py`

## Usage

### Command Line

```bash
# Clean data for a category (works with all 5 categories)
make clean cat=medical-dictionaries
make clean cat=clinical-data
make clean cat=reference-data
make clean cat=medical-conversations
make clean cat=epidemiology-data

# Or run directly
python pipelines/clean_data.py clinical-data
```

### Python API

```python
from pipelines.clean_data import run

# Basic usage (works with any category)
run(category="clinical-data")

# With custom options
run(
    category="reference-data",
    remove_duplicates=True,
    enable_phi_detection=True,
    cleaning_rules={
        "normalize_whitespace": True,
        "remove_control_chars": True,
        "handle_missing_values": "none",
    }
)
```

## Configuration

Cleaning rules can be configured in `config/dataset_configs.yaml`:

```yaml
datasets:
  medical-dictionaries:
    cleaning:
      enabled: true
      rules:
        normalize_whitespace: true
        remove_control_chars: true
        handle_missing_values: "none"  # Options: "none", "empty_string", "remove"
        remove_duplicates: true
        enable_phi_detection: false
```

## Output

The cleaning pipeline produces:

1. **cleaned_data.jsonl** - Cleaned records in JSONL format
2. **cleaning_summary.json** - Summary of cleaning operations:
   ```json
   {
     "total_records": 150,
     "source_files": 3,
     "output_file": "data/medical-dictionaries/cleaned/cleaned_data.jsonl",
     "cleaning_rules_applied": {...},
     "duplicates_removed": true,
     "phi_detection_enabled": false
   }
   ```

## DataCleaner Class

The `DataCleaner` utility class provides static methods for cleaning operations:

```python
from pipelines.clean_data import DataCleaner

# Clean text
cleaned = DataCleaner.clean_text("  messy   text  ")

# Normalize whitespace
normalized = DataCleaner.normalize_whitespace("text   with   spaces")

# Remove duplicates
unique_records = DataCleaner.remove_duplicates(records)

# Validate data types
validated = DataCleaner.validate_data_types(data, schema)

# Handle missing values
cleaned = DataCleaner.handle_missing_values(data, fill_strategy="none")
```

## PHI Detection

To enable PHI detection:

1. Set `enable_phi_detection: true` in configuration, or
2. Pass `enable_phi_detection=True` to the `run()` function

The pipeline will:
- Scan each input file for PHI patterns
- Log warnings when patterns are detected
- Continue processing (does not stop pipeline)

Example output:
```
WARNING: PHI patterns detected in icd10_codes.json: 2 findings. Review recommended.
```

## Best Practices

1. **Always review PHI warnings** - If PHI is detected, review the data before proceeding
2. **Use appropriate missing value strategy** - Choose based on your use case
3. **Enable duplicate removal** - Unless you need to preserve all records
4. **Check cleaning summary** - Review the summary to understand what was cleaned
5. **Version control cleaned data** - Use version_manager.py to track cleaned data versions

## Troubleshooting

### Issue: No output file created
- Check that input directory contains JSON files
- Verify file permissions
- Check logs for errors

### Issue: PHI detection not working
- Ensure `scripts/phi_detector.py` exists
- Check that `enable_phi_detection=True` is set
- Review import errors in logs

### Issue: Too many duplicates removed
- Review duplicate detection logic
- Check if data format is correct
- Consider adjusting duplicate detection criteria

## Next Steps

After cleaning, proceed to [Data Standardization](DATA_STANDARDIZATION_GUIDE.md) to validate and standardize the cleaned data.


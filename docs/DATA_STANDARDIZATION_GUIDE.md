# Data Standardization Guide

This guide explains how to use the data standardization pipeline to validate schemas, map fields, and produce standardized output formats.

## Overview

The data standardization pipeline (`pipelines/standardize_data.py`) takes cleaned data and applies schema validation, field mapping, and data quality checks to produce standardized output in your chosen format (JSONL, Parquet, or CSV).

## Pipeline Flow

```
Cleaned Data (data/<category>/cleaned/) 
  → Standardization Pipeline 
  → Standardized Data (data/<category>/standardized/)
```

## Features

### Schema Validation
- Validates data types (str, int, float, bool)
- Checks required fields
- Validates string length constraints (min_length, max_length)
- Reports validation errors

### Field Mapping
- Maps old field names to standardized field names
- Preserves unmapped fields
- Handles missing fields gracefully

### Data Quality Checks
- Total record counts
- Records with missing required fields
- Records with invalid types
- Duplicate records

### Multiple Output Formats
- **JSONL**: Line-delimited JSON (default)
- **Parquet**: Columnar format for analytics
- **CSV**: Comma-separated values

## Usage

### Command Line

```bash
# Standardize data for a category (works with all 5 categories)
make standardize cat=medical-dictionaries
make standardize cat=clinical-data
make standardize cat=reference-data
make standardize cat=medical-conversations
make standardize cat=epidemiology-data

# Or run directly
python pipelines/standardize_data.py clinical-data
```

### Python API

```python
from pipelines.standardize_data import run

# Basic usage (works with any category)
run(category="clinical-data")

# With custom options
run(
    category="reference-data",
    schema={
        "code": {"type": str, "required": True, "min_length": 1},
        "description": {"type": str, "required": False},
    },
    field_mapping={
        "code_value": "code",
        "description": "description",
    },
    output_format="parquet"
)
```

## Configuration

Standardization settings can be configured in `config/dataset_configs.yaml` for each category:

```yaml
datasets:
  # Example: medical-dictionaries category
  medical-dictionaries:
    standardization:
      enabled: true
      schema:
        code:
          type: str
          required: true
          min_length: 1
        description:
          type: str
          required: false
        source_file:
          type: str
          required: true
      field_mapping:
        code_value: code
        description: description
    output:
      format: jsonl  # Options: jsonl, parquet, csv
      path: data/medical-dictionaries/standardized
      filename: standardized_data
  
  # Example: clinical-data category (different schema)
  clinical-data:
    standardization:
      enabled: true
      schema:
        patient_id:
          type: str
          required: false
        test_name:
          type: str
          required: false
        test_result:
          type: str
          required: false
        source_file:
          type: str
          required: true
    output:
      format: jsonl
      path: data/clinical-data/standardized
      filename: standardized_data
```

## Schema Definition

Schemas define the expected structure and constraints for standardized data:

```python
schema = {
    "field_name": {
        "type": str,           # Expected type: str, int, float, bool
        "required": True,      # Whether field is required
        "min_length": 1,       # Minimum string length (optional)
        "max_length": 100,     # Maximum string length (optional)
        "default": "value"     # Default value if missing (optional)
    }
}
```

### Type Validation

The pipeline validates that values match expected types:
- `str`: String values
- `int`: Integer values
- `float`: Floating-point values
- `bool`: Boolean values

### Required Fields

Fields marked as `required: true` must be present in the data. Missing required fields will cause records to be rejected.

### String Length Constraints

For string fields, you can specify:
- `min_length`: Minimum number of characters
- `max_length`: Maximum number of characters

## Field Mapping

Field mapping transforms input field names to standardized output field names:

```yaml
field_mapping:
  old_field_name: new_field_name
  another_field: standardized_field
```

Example:
- Input: `{"code_value": "I10", "desc": "Essential hypertension"}`
- After mapping: `{"code": "I10", "description": "Essential hypertension"}`

## Output Formats

### JSONL (Default)
Line-delimited JSON format, one record per line:
```json
{"code": "I10", "description": "Essential hypertension"}
{"code": "E11", "description": "Type 2 diabetes mellitus"}
```

### Parquet
Columnar format optimized for analytics:
```python
import pandas as pd
df = pd.read_parquet("data/medical-dictionaries/standardized/standardized_data.parquet")
```

### CSV
Comma-separated values:
```csv
code,description,source_file
I10,Essential hypertension,icd10_codes.json
E11,Type 2 diabetes mellitus,icd10_codes.json
```

## Output Files

The standardization pipeline produces:

1. **standardized_data.{format}** - Standardized records
2. **standardization_report.json** - Quality report:
   ```json
   {
     "total_input_records": 150,
     "total_output_records": 148,
     "quality_checks": {
       "total_records": 148,
       "records_with_missing_required_fields": 0,
       "records_with_invalid_types": 0,
       "duplicate_records": 0
     },
     "output_file": "data/medical-dictionaries/standardized/standardized_data.jsonl",
     "output_format": "jsonl"
   }
   ```

## SchemaValidator Class

The `SchemaValidator` utility class provides validation methods:

```python
from pipelines.standardize_data import SchemaValidator

# Validate a record
is_valid, errors = SchemaValidator.validate_record(record, schema)

# Apply field mapping
mapped_record = SchemaValidator.apply_field_mapping(record, field_mapping)
```

## Data Quality Checks

The pipeline automatically runs quality checks:

1. **Total Records**: Count of all input and output records
2. **Missing Required Fields**: Records rejected due to missing required fields
3. **Invalid Types**: Records with type mismatches
4. **Duplicates**: Duplicate records in output

## Best Practices

1. **Define clear schemas** - Specify all required fields and constraints
2. **Use field mapping** - Standardize field names across datasets
3. **Review quality reports** - Check for rejected records and understand why
4. **Choose appropriate output format**:
   - JSONL: Good for streaming, line-by-line processing
   - Parquet: Best for analytics, large datasets
   - CSV: Simple, human-readable format
5. **Version control standardized data** - Use version_manager.py to track versions

## Troubleshooting

### Issue: Many records rejected
- Check schema requirements - may be too strict
- Review validation errors in logs
- Verify input data format matches expectations

### Issue: Type validation failures
- Check data types in cleaned data
- Ensure schema types match actual data
- Consider data type conversion in cleaning stage

### Issue: Field mapping not working
- Verify field names in input data
- Check field_mapping configuration
- Review logs for mapping issues

### Issue: Output format errors
- Ensure required dependencies installed (pandas for Parquet/CSV)
- Check file permissions
- Verify output directory exists

## Example: Complete Workflow

```bash
# Example workflow for clinical-data (same process works for all categories)
# 1. Ingest data
make ingest cat=clinical-data

# 2. Clean data
make clean cat=clinical-data

# 3. Standardize data
make standardize cat=clinical-data

# 4. Check results
cat data/clinical-data/standardized/standardization_report.json

# You can run the same pipeline for other categories:
# make pipeline cat=medical-dictionaries
# make pipeline cat=reference-data
# make pipeline cat=medical-conversations
# make pipeline cat=epidemiology-data
```

## Next Steps

After standardization, your data is ready for:
- Analysis and reporting
- Integration with other systems
- Further processing pipelines
- Data export and sharing


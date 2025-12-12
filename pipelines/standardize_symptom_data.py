#!/usr/bin/env python3
"""
Data standardization pipeline for symptom-data.

Reads cleaned data and produces standardized data with schema validation,
field mapping, and data quality checks.
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SchemaValidator:
    """Utility class for schema validation."""

    @staticmethod
    def validate_record(record: Dict, schema: Dict[str, Any]) -> tuple:
        """
        Validate a record against a schema.

        Args:
            record: Record to validate
            schema: Schema definition with field names and constraints

        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []

        for field_name, field_spec in schema.items():
            if field_spec.get("required", False) and field_name not in record:
                errors.append(f"Missing required field: {field_name}")
                continue

            if field_name in record:
                value = record[field_name]
                expected_type = field_spec.get("type")

                # Type validation
                if expected_type and not isinstance(value, expected_type):
                    errors.append(f"Field {field_name} has wrong type. Expected {expected_type.__name__}, got {type(value).__name__}")

                # Additional constraints
                if "min_length" in field_spec and isinstance(value, str) and len(value) < field_spec["min_length"]:
                    errors.append(f"Field {field_name} is too short (min_length: {field_spec['min_length']})")

                if "max_length" in field_spec and isinstance(value, str) and len(value) > field_spec["max_length"]:
                    errors.append(f"Field {field_name} is too long (max_length: {field_spec['max_length']})")

        return len(errors) == 0, errors

    @staticmethod
    def apply_field_mapping(record: Dict, field_mapping: Dict[str, str]) -> Dict:
        """
        Apply field mapping to a record.

        Args:
            record: Record to transform
            field_mapping: Dictionary mapping old field names to new field names

        Returns:
            Record with mapped field names
        """
        mapped_record = {}
        for old_field, new_field in field_mapping.items():
            if old_field in record:
                mapped_record[new_field] = record[old_field]
            else:
                # Keep the new field name if old field doesn't exist
                mapped_record[new_field] = None

        # Keep any fields not in the mapping
        for key, value in record.items():
            if key not in field_mapping:
                mapped_record[key] = value

        return mapped_record


# Standard schema for symptom data
SYMPTOM_DATA_SCHEMA = {
    "symptom": {"type": str, "required": True, "min_length": 1},
    "description": {"type": str, "required": False},
    "source_file": {"type": str, "required": True},
}

# Field mapping for symptom data
SYMPTOM_FIELD_MAPPING = {
    "symptom": "symptom_name",
    "description": "description",
    "common_causes": "causes",
    "severity_levels": "severity",
}


def standardize_record(record: Dict, schema: Dict, field_mapping: Optional[Dict] = None) -> Optional[Dict]:
    """
    Standardize a single record.

    Args:
        record: Record to standardize
        schema: Schema definition
        field_mapping: Optional field mapping

    Returns:
        Standardized record or None if validation fails
    """
    # Apply field mapping if provided
    if field_mapping:
        record = SchemaValidator.apply_field_mapping(record, field_mapping)

    # Validate against schema
    is_valid, errors = SchemaValidator.validate_record(record, schema)

    if not is_valid:
        logger.warning(f"Record validation failed: {errors}")
        return None

    # Ensure all schema fields are present with defaults
    standardized = {}
    for field_name, field_spec in schema.items():
        if field_name in record:
            standardized[field_name] = record[field_name]
        else:
            # Use default value if specified
            if "default" in field_spec:
                standardized[field_name] = field_spec["default"]
            elif not field_spec.get("required", False):
                standardized[field_name] = None

    return standardized


def run_quality_checks(data: List[Dict]) -> Dict[str, Any]:
    """
    Run data quality checks on standardized data.

    Args:
        data: List of standardized records

    Returns:
        Dictionary with quality check results
    """
    checks = {
        "total_records": len(data),
        "records_with_missing_required_fields": 0,
        "records_with_invalid_types": 0,
        "duplicate_records": 0,
    }

    if not data:
        return checks

    # Check for duplicates
    seen = set()
    for record in data:
        record_str = json.dumps(record, sort_keys=True)
        if record_str in seen:
            checks["duplicate_records"] += 1
        else:
            seen.add(record_str)

    return checks


def run(
    input_dir: str = "data/symptom-data/cleaned",
    output_dir: str = "data/symptom-data/standardized",
    schema: Optional[Dict] = None,
    field_mapping: Optional[Dict] = None,
    output_format: str = "jsonl",
) -> None:
    """
    Run the standardization pipeline.

    Args:
        input_dir: Input directory containing cleaned data
        output_dir: Output directory for standardized data
        schema: Schema definition (uses default if None)
        field_mapping: Field mapping (uses default if None)
        output_format: Output format ('jsonl', 'parquet', 'csv')
    """
    input_path = Path(input_dir)
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    # Use default schema and mapping if not provided
    if schema is None:
        schema = SYMPTOM_DATA_SCHEMA
    if field_mapping is None:
        field_mapping = SYMPTOM_FIELD_MAPPING

    # Load cleaned data
    cleaned_file = input_path / "cleaned_data.jsonl"
    if not cleaned_file.exists():
        logger.error(f"Cleaned data file not found: {cleaned_file}")
        return

    all_records = []
    with cleaned_file.open("r", encoding="utf-8") as f:
        for line in f:
            try:
                record = json.loads(line.strip())
                all_records.append(record)
            except json.JSONDecodeError as e:
                logger.warning(f"Skipping invalid JSON line: {e}")
                continue

    logger.info(f"Loaded {len(all_records)} records from {cleaned_file}")

    # Standardize records
    standardized_records = []
    for record in all_records:
        standardized = standardize_record(record, schema, field_mapping)
        if standardized:
            standardized_records.append(standardized)

    logger.info(f"Standardized {len(standardized_records)} records (removed {len(all_records) - len(standardized_records)} invalid records)")

    # Run quality checks
    quality_results = run_quality_checks(standardized_records)
    logger.info(f"Quality check results: {quality_results}")

    # Save standardized data
    if output_format == "jsonl":
        output_file = output_path / "standardized_data.jsonl"
        with output_file.open("w", encoding="utf-8") as f:
            for record in standardized_records:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
    elif output_format == "parquet":
        output_file = output_path / "standardized_data.parquet"
        df = pd.DataFrame(standardized_records)
        df.to_parquet(output_file, index=False)
    elif output_format == "csv":
        output_file = output_path / "standardized_data.csv"
        df = pd.DataFrame(standardized_records)
        df.to_csv(output_file, index=False)
    else:
        raise ValueError(f"Unsupported output format: {output_format}")

    logger.info(f"Wrote {len(standardized_records)} standardized records to {output_file}")

    # Save quality report
    quality_report = {
        "total_input_records": len(all_records),
        "total_output_records": len(standardized_records),
        "quality_checks": quality_results,
        "output_file": str(output_file),
        "output_format": output_format,
    }
    report_file = output_path / "standardization_report.json"
    with report_file.open("w", encoding="utf-8") as f:
        json.dump(quality_report, f, indent=2)

    logger.info(f"Created standardization report: {report_file}")


if __name__ == "__main__":
    run()


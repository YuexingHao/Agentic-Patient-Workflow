#!/usr/bin/env python3
"""
Generic data standardization pipeline.

Reads cleaned data from S3 and produces standardized data with schema validation,
field mapping, and data quality checks. Works with any dataset category.
"""

import json
import logging
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from config.config_loader import ConfigLoader
from utils.logging_config import setup_logging
from utils.s3_storage import S3Storage

# Configure logging (centralized)
setup_logging()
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
                    errors.append(
                        f"Field {field_name} has wrong type. Expected {expected_type.__name__}, got {type(value).__name__}"
                    )

                # Additional constraints
                if (
                    "min_length" in field_spec
                    and isinstance(value, str)
                    and len(value) < field_spec["min_length"]
                ):
                    errors.append(
                        f"Field {field_name} is too short (min_length: {field_spec['min_length']})"
                    )

                if (
                    "max_length" in field_spec
                    and isinstance(value, str)
                    and len(value) > field_spec["max_length"]
                ):
                    errors.append(
                        f"Field {field_name} is too long (max_length: {field_spec['max_length']})"
                    )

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


def standardize_record(
    record: Dict, schema: Dict, field_mapping: Optional[Dict] = None
) -> Optional[Dict]:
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
    category: str,
    schema: Optional[Dict] = None,
    field_mapping: Optional[Dict] = None,
    output_format: Optional[str] = None,
) -> None:
    """
    Run the standardization pipeline.

    Args:
        category: Dataset category (e.g., 'medical-dictionaries', 'clinical-data', 'reference-data', 'medical-conversations', 'epidemiology-data')
        schema: Schema definition (defaults to config if None)
        field_mapping: Field mapping (defaults to config if None)
        output_format: Output format ('jsonl', 'parquet', 'csv') (defaults to config if None)
    """
    s3_storage = S3Storage()
    config_loader = ConfigLoader()

    # Load configuration for this category
    try:
        dataset_config = config_loader.get_dataset_config(category)
        output_config = dataset_config.get("output", {})
    except ValueError:
        logger.warning(
            f"Configuration not found for category '{category}', using defaults"
        )
        output_config = {}

    # Use provided schema or load from config
    if schema is None:
        try:
            schema = config_loader.get_standardization_schema(category)
            # Convert string type names to actual types
            if schema:
                type_map = {"str": str, "int": int, "float": float, "bool": bool}
                for field_name, field_spec in schema.items():
                    if isinstance(field_spec, dict) and "type" in field_spec:
                        type_name = field_spec["type"]
                        if isinstance(type_name, str) and type_name in type_map:
                            field_spec["type"] = type_map[type_name]
        except (ValueError, KeyError):
            schema = None

        if not schema:
            logger.warning(
                f"No schema found in config for category '{category}'. Skipping validation."
            )

    # Use provided field_mapping or load from config
    if field_mapping is None:
        try:
            field_mapping = config_loader.get_field_mapping(category)
            if not field_mapping:
                field_mapping = None
        except (ValueError, KeyError):
            field_mapping = None

    # Use provided output_format or load from config
    if output_format is None:
        output_format = output_config.get("format", "jsonl")

    # Load cleaned data from S3
    if not s3_storage.file_exists(category, "cleaned", "cleaned_data.jsonl"):
        logger.error(f"Cleaned data file not found in S3 for category {category}")
        return

    cleaned_data = s3_storage.download_data(category, "cleaned", "cleaned_data.jsonl")

    # Parse JSONL content
    all_records = []
    if isinstance(cleaned_data, str):
        for line in cleaned_data.strip().split("\n"):
            if line.strip():
                try:
                    record = json.loads(line.strip())
                    all_records.append(record)
                except json.JSONDecodeError as e:
                    logger.warning(f"Skipping invalid JSON line: {e}")
                    continue
    elif isinstance(cleaned_data, list):
        all_records = cleaned_data
    else:
        logger.error("Unexpected data format from S3")
        return

    logger.info(f"Loaded {len(all_records)} records from S3")

    # If no schema provided, skip validation but still process records
    if schema is None:
        logger.warning(
            f"No schema provided for category {category}. Skipping validation."
        )
        standardized_records = all_records
    else:
        # Standardize records
        standardized_records = []
        for record in all_records:
            standardized = standardize_record(record, schema, field_mapping)
            if standardized:
                standardized_records.append(standardized)

        removed_count = len(all_records) - len(standardized_records)
        logger.info(
            f"Standardized {len(standardized_records)} records "
            f"(removed {removed_count} invalid records)"
        )

    # Run quality checks
    quality_results = run_quality_checks(standardized_records)
    logger.info(f"Quality check results: {quality_results}")

    # Save standardized data to S3
    if output_format == "jsonl":
        jsonl_content = "\n".join(
            json.dumps(record, ensure_ascii=False) for record in standardized_records
        )
        s3_storage.upload_data(
            jsonl_content, category, "standardized", "standardized_data.jsonl"
        )
        output_s3_path = f"s3://{s3_storage.processed_bucket}/{category}/standardized/standardized_data.jsonl"
    elif output_format == "parquet":
        df = pd.DataFrame(standardized_records)
        with tempfile.NamedTemporaryFile(suffix=".parquet", delete=False) as tmp_file:
            tmp_path = Path(tmp_file.name)
            df.to_parquet(tmp_path, index=False)
            s3_storage.upload_file(
                tmp_path, category, "standardized", "standardized_data.parquet"
            )
            tmp_path.unlink()
        output_s3_path = f"s3://{s3_storage.processed_bucket}/{category}/standardized/standardized_data.parquet"
    elif output_format == "csv":
        df = pd.DataFrame(standardized_records)
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as tmp_file:
            tmp_path = Path(tmp_file.name)
            df.to_csv(tmp_path, index=False)
            s3_storage.upload_file(
                tmp_path, category, "standardized", "standardized_data.csv"
            )
            tmp_path.unlink()
        output_s3_path = f"s3://{s3_storage.processed_bucket}/{category}/standardized/standardized_data.csv"
    else:
        raise ValueError(f"Unsupported output format: {output_format}")

    logger.info(
        f"Wrote {len(standardized_records)} standardized records to S3: {output_s3_path}"
    )

    # Save quality report to S3
    quality_report = {
        "total_input_records": len(all_records),
        "total_output_records": len(standardized_records),
        "quality_checks": quality_results,
        "output_file": output_s3_path,
        "output_format": output_format,
    }
    s3_storage.upload_data(
        quality_report, category, "metadata", "standardization_report.json"
    )
    logger.info("Created standardization report in S3")


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        logger.error("Usage: python pipelines/standardize_data.py <category>")
        sys.exit(1)
    category = sys.argv[1]
    run(category=category)

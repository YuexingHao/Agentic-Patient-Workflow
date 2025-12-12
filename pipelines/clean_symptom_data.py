#!/usr/bin/env python3
"""
Data cleaning pipeline for symptom-data.

Reads raw data files and produces cleaned data in data/symptom-data/cleaned.
Removes chunking logic (ML-specific) and focuses on data cleaning and validation.
"""

import json
import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import pandas as pd

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataCleaner:
    """Utility class for data cleaning operations."""

    @staticmethod
    def clean_text(text: Union[str, Any]) -> str:
        """
        Clean and normalize text data.

        Args:
            text: Text to clean

        Returns:
            Cleaned text string
        """
        if not isinstance(text, str):
            if text is None:
                return ""
            return str(text).strip()

        # Remove extra whitespace
        text = " ".join(text.strip().split())

        # Remove control characters
        text = re.sub(r"[\x00-\x1f\x7f-\x9f]", "", text)

        return text

    @staticmethod
    def normalize_whitespace(text: str) -> str:
        """Normalize whitespace in text."""
        if not isinstance(text, str):
            return ""
        return re.sub(r"\s+", " ", text.strip())

    @staticmethod
    def remove_duplicates(data: List[Dict]) -> List[Dict]:
        """
        Remove duplicate records from a list of dictionaries.

        Args:
            data: List of dictionaries

        Returns:
            List with duplicates removed
        """
        seen = set()
        unique_data = []
        for item in data:
            # Create a hashable representation
            item_str = json.dumps(item, sort_keys=True)
            if item_str not in seen:
                seen.add(item_str)
                unique_data.append(item)
        return unique_data

    @staticmethod
    def validate_data_types(data: Dict, schema: Optional[Dict[str, type]] = None) -> Dict:
        """
        Validate and convert data types according to schema.

        Args:
            data: Dictionary to validate
            schema: Optional schema mapping field names to expected types

        Returns:
            Dictionary with validated/converted types
        """
        if schema is None:
            return data

        validated = {}
        for key, expected_type in schema.items():
            if key in data:
                value = data[key]
                try:
                    if expected_type == int:
                        validated[key] = int(value)
                    elif expected_type == float:
                        validated[key] = float(value)
                    elif expected_type == str:
                        validated[key] = str(value)
                    elif expected_type == bool:
                        validated[key] = bool(value)
                    else:
                        validated[key] = value
                except (ValueError, TypeError):
                    logger.warning(f"Could not convert {key}={value} to {expected_type.__name__}")
                    validated[key] = value
            else:
                validated[key] = None

        return validated

    @staticmethod
    def handle_missing_values(data: Union[Dict, List], fill_strategy: str = "none") -> Union[Dict, List]:
        """
        Handle missing values in data.

        Args:
            data: Dictionary or list to process
            fill_strategy: Strategy for handling missing values ('none', 'empty_string', 'remove')

        Returns:
            Data with missing values handled
        """
        if isinstance(data, dict):
            cleaned = {}
            for key, value in data.items():
                if value is None or value == "":
                    if fill_strategy == "empty_string":
                        cleaned[key] = ""
                    elif fill_strategy == "remove":
                        continue  # Skip this key
                    else:
                        cleaned[key] = None
                else:
                    cleaned[key] = value
            return cleaned
        elif isinstance(data, list):
            if fill_strategy == "remove":
                return [item for item in data if item is not None and item != ""]
            return data
        return data


def clean_json_data(data: Union[Dict, List], source_file: str) -> List[Dict]:
    """
    Clean JSON data structure.

    Args:
        data: JSON data (dict or list)
        source_file: Source filename for tracking

    Returns:
        List of cleaned records
    """
    cleaned_records = []

    if isinstance(data, dict):
        # Flatten nested dictionaries
        cleaned_record = {}
        for key, value in data.items():
            if isinstance(value, (dict, list)):
                # For nested structures, convert to JSON string
                cleaned_record[key] = json.dumps(value)
            else:
                cleaned_record[key] = DataCleaner.clean_text(value)
        cleaned_record["source_file"] = source_file
        cleaned_records.append(cleaned_record)
    elif isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                cleaned_record = {}
                for key, value in item.items():
                    if isinstance(value, (dict, list)):
                        cleaned_record[key] = json.dumps(value)
                    else:
                        cleaned_record[key] = DataCleaner.clean_text(value)
                cleaned_record["source_file"] = source_file
                cleaned_records.append(cleaned_record)
            else:
                # Simple list items
                cleaned_records.append({"value": DataCleaner.clean_text(item), "source_file": source_file})

    return cleaned_records


def run(
    input_dir: str = "data/symptom-data/raw",
    output_dir: str = "data/symptom-data/cleaned",
    remove_duplicates: bool = True,
    enable_phi_detection: bool = False,
    cleaning_rules: Optional[Dict[str, Any]] = None,
) -> None:
    """
    Run the cleaning pipeline.

    Args:
        input_dir: Input directory containing raw data
        output_dir: Output directory for cleaned data
        remove_duplicates: Whether to remove duplicate records
        enable_phi_detection: Whether to enable PHI detection (requires scripts/phi_detector.py)
        cleaning_rules: Optional dictionary of cleaning rules to apply
    """
    input_path = Path(input_dir)
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    all_cleaned_records = []

    # Apply cleaning rules if provided
    if cleaning_rules is None:
        cleaning_rules = {
            "normalize_whitespace": True,
            "remove_control_chars": True,
            "handle_missing_values": "none",
        }

    # Process all JSON files in the input directory
    for json_file in sorted(input_path.glob("*.json")):
        try:
            data = json.loads(json_file.read_text(encoding="utf-8"))
            logger.info(f"Processing file: {json_file.name}")

            # Clean the data
            cleaned_records = clean_json_data(data, json_file.name)

            # Apply additional cleaning based on rules
            if cleaning_rules.get("normalize_whitespace", False):
                for record in cleaned_records:
                    for key, value in record.items():
                        if isinstance(value, str):
                            record[key] = DataCleaner.normalize_whitespace(value)

            # PHI detection (optional)
            if enable_phi_detection:
                try:
                    from scripts.phi_detector import PHIDetector

                    phi_detector = PHIDetector()
                    phi_findings = phi_detector.scan_file(str(json_file))
                    if phi_findings:
                        logger.warning(f"PHI patterns detected in {json_file.name}: {len(phi_findings)} findings. Review recommended.")
                except ImportError:
                    logger.warning("PHI detector not available. Install required dependencies.")
                except Exception as e:
                    logger.warning(f"PHI detection failed for {json_file.name}: {e}")

            all_cleaned_records.extend(cleaned_records)

        except json.JSONDecodeError as e:
            logger.warning(f"Skipping invalid JSON file {json_file.name}: {e}")
            continue
        except Exception as e:
            logger.error(f"Error processing {json_file.name}: {e}")
            continue

    # Remove duplicates if requested
    if remove_duplicates:
        original_count = len(all_cleaned_records)
        all_cleaned_records = DataCleaner.remove_duplicates(all_cleaned_records)
        removed_count = original_count - len(all_cleaned_records)
        if removed_count > 0:
            logger.info(f"Removed {removed_count} duplicate records")

    # Write cleaned data to JSONL file
    output_file = output_path / "cleaned_data.jsonl"
    with output_file.open("w", encoding="utf-8") as f:
        for record in all_cleaned_records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    logger.info(f"Wrote {len(all_cleaned_records)} cleaned records to {output_file}")

    # Also create a summary
    summary = {
        "total_records": len(all_cleaned_records),
        "source_files": len(list(input_path.glob("*.json"))),
        "output_file": str(output_file),
        "cleaning_rules_applied": cleaning_rules,
        "duplicates_removed": remove_duplicates,
        "phi_detection_enabled": enable_phi_detection,
    }
    summary_file = output_path / "cleaning_summary.json"
    with summary_file.open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    logger.info(f"Created cleaning summary: {summary_file}")


if __name__ == "__main__":
    run()


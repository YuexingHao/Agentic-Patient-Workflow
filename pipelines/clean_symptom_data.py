#!/usr/bin/env python3
"""
Data cleaning pipeline for symptom-data.

Reads raw data files and produces cleaned data in data/symptom-data/cleaned.
Performs data cleaning, normalization, duplicate removal, and validation.
"""

import json
import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from utils.s3_storage import S3Storage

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
    category: str = "symptom-data",
    remove_duplicates: bool = True,
    enable_phi_detection: bool = False,
    cleaning_rules: Optional[Dict[str, Any]] = None,
) -> None:
    """
    Run the cleaning pipeline.

    Args:
        category: Dataset category (e.g., 'symptom-data')
        remove_duplicates: Whether to remove duplicate records
        enable_phi_detection: Whether to enable PHI detection (requires scripts/phi_detector.py)
        cleaning_rules: Optional dictionary of cleaning rules to apply
    """
    s3_storage = S3Storage()
    all_cleaned_records = []

    # Apply cleaning rules if provided
    if cleaning_rules is None:
        cleaning_rules = {
            "normalize_whitespace": True,
            "remove_control_chars": True,
            "handle_missing_values": "none",
        }

    # List all JSON files in S3 raw bucket
    raw_files = s3_storage.list_files(category, "raw")
    json_files = [f for f in raw_files if f.endswith(".json")]

    if not json_files:
        logger.warning(f"No JSON files found in S3 for category {category}")
        return

    # Process all JSON files from S3
    for json_filename in sorted(json_files):
        try:
            # Download file from S3
            data = s3_storage.download_data(category, "raw", json_filename)
            logger.info(f"Processing file: {json_filename}")

            # Clean the data
            cleaned_records = clean_json_data(data, json_filename)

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
                    import tempfile

                    # Download file temporarily for PHI detection
                    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as tmp_file:
                        tmp_path = Path(tmp_file.name)
                        json.dump(data, tmp_file, indent=2)
                    
                    phi_detector = PHIDetector()
                    phi_findings = phi_detector.scan_file(str(tmp_path))
                    tmp_path.unlink()  # Clean up
                    
                    if phi_findings:
                        logger.warning(f"PHI patterns detected in {json_filename}: {len(phi_findings)} findings. Review recommended.")
                except ImportError:
                    logger.warning("PHI detector not available. Install required dependencies.")
                except Exception as e:
                    logger.warning(f"PHI detection failed for {json_filename}: {e}")

            all_cleaned_records.extend(cleaned_records)

        except json.JSONDecodeError as e:
            logger.warning(f"Skipping invalid JSON file {json_filename}: {e}")
            continue
        except Exception as e:
            logger.error(f"Error processing {json_filename}: {e}")
            continue

    # Remove duplicates if requested
    if remove_duplicates:
        original_count = len(all_cleaned_records)
        all_cleaned_records = DataCleaner.remove_duplicates(all_cleaned_records)
        removed_count = original_count - len(all_cleaned_records)
        if removed_count > 0:
            logger.info(f"Removed {removed_count} duplicate records")

    # Write cleaned data to JSONL format and upload to S3
    import io
    jsonl_content = "\n".join(json.dumps(record, ensure_ascii=False) for record in all_cleaned_records)
    s3_storage.upload_data(jsonl_content, category, "cleaned", "cleaned_data.jsonl")
    logger.info(f"Wrote {len(all_cleaned_records)} cleaned records to S3")

    # Also create a summary
    summary = {
        "total_records": len(all_cleaned_records),
        "source_files": len(json_files),
        "output_file": f"s3://{s3_storage.processed_bucket}/{category}/cleaned/cleaned_data.jsonl",
        "cleaning_rules_applied": cleaning_rules,
        "duplicates_removed": remove_duplicates,
        "phi_detection_enabled": enable_phi_detection,
    }
    s3_storage.upload_data(summary, category, "metadata", "cleaning_summary.json")
    logger.info(f"Created cleaning summary in S3")


if __name__ == "__main__":
    import sys
    category = sys.argv[1] if len(sys.argv) > 1 else "symptom-data"
    run(category=category)


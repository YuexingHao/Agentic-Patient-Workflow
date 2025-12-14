#!/usr/bin/env python3
"""
CLI tool for uploading medical data files.

Supports single file uploads, directory uploads, and batch processing
with automatic classification and validation.
"""

import json
import logging
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import click
from dotenv import load_dotenv

from config.config_loader import ConfigLoader
from pipelines.base_ingestion import BaseIngestionPipeline
from pipelines.classify_data import DataClassifier
from utils.logging_config import setup_logging
from utils.s3_storage import S3Storage


class UploadIngestionPipeline(BaseIngestionPipeline):
    """
    Concrete implementation for upload processing.

    Note: The ingest() method is intentionally a stub and not used.
    Upload processing uses process_uploaded_files() instead, which is
    called from the UploadTool.process_upload() method.
    """

    def ingest(self) -> Dict[str, str]:
        """
        Stub implementation - not used for uploads.

        This method is required by BaseIngestionPipeline but is never called
        during upload processing. The upload flow uses process_uploaded_files()
        instead, which handles uploaded files directly.
        """
        return {}


# Load environment variables
load_dotenv()

# Configure logging (centralized)
setup_logging()
logger = logging.getLogger(__name__)


class UploadValidator:
    """Validates uploaded files against configuration rules."""

    def __init__(self, category: str, config_loader: Optional[ConfigLoader] = None):
        """
        Initialize the upload validator.

        Args:
            category: Dataset category name
            config_loader: Optional ConfigLoader instance
        """
        self.category = category
        self.config_loader = config_loader or ConfigLoader()
        self.dataset_config = self.config_loader.get_dataset_config(category)
        self.upload_config = self.dataset_config.get("upload", {})

    def validate_file_size(self, file_path: Path) -> Tuple[bool, Optional[str]]:
        """
        Validate file size against configured limits.

        Returns:
            (is_valid, error_message)
        """
        max_size_mb = self._parse_size(self.upload_config.get("max_file_size", "100MB"))
        file_size_mb = file_path.stat().st_size / (1024 * 1024)

        if file_size_mb > max_size_mb:
            return (
                False,
                f"File size {file_size_mb:.2f}MB exceeds maximum {max_size_mb}MB",
            )

        return True, None

    def validate_file_format(self, file_path: Path) -> Tuple[bool, Optional[str]]:
        """
        Validate file format against allowed formats.

        Returns:
            (is_valid, error_message)
        """
        allowed_formats = self.upload_config.get(
            "allowed_formats", ["csv", "json", "jsonl", "txt", "pdf"]
        )
        file_extension = file_path.suffix.lstrip(".").lower()

        if file_extension not in allowed_formats:
            return (
                False,
                f"File format '{file_extension}' not allowed. Allowed: {', '.join(allowed_formats)}",
            )

        return True, None

    def validate_required_fields(self, file_path: Path) -> Tuple[bool, Optional[str]]:
        """
        Validate that required fields are present (for structured data).

        Returns:
            (is_valid, error_message)
        """
        required_fields = self.upload_config.get("required_fields", [])
        if not required_fields:
            return True, None

        # Try to read and check fields
        try:
            if file_path.suffix.lower() == ".json":
                with open(file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, list) and len(data) > 0:
                        data = data[0]
                    elif isinstance(data, dict):
                        pass
                    else:
                        return True, None  # Can't validate non-dict/list

                    missing = [field for field in required_fields if field not in data]
                    if missing:
                        return False, f"Missing required fields: {', '.join(missing)}"

            elif file_path.suffix.lower() == ".csv":
                import pandas as pd

                df = pd.read_csv(file_path, nrows=1)
                missing = [
                    field for field in required_fields if field not in df.columns
                ]
                if missing:
                    return False, f"Missing required fields: {', '.join(missing)}"
        except Exception as e:
            logger.warning(f"Could not validate required fields: {e}")
            # Don't fail validation if we can't read the file

        return True, None

    def _parse_size(self, size_str: str) -> float:
        """Parse size string like '100MB' to megabytes."""
        size_str = size_str.upper().strip()
        if size_str.endswith("MB"):
            return float(size_str[:-2])
        elif size_str.endswith("GB"):
            return float(size_str[:-2]) * 1024
        elif size_str.endswith("KB"):
            return float(size_str[:-2]) / 1024
        else:
            # Assume MB if no unit
            return float(size_str)


class UploadTool:
    """Main upload tool for medical data files."""

    def __init__(self, category: str, output_directory: str = "data"):
        """
        Initialize the upload tool.

        Args:
            category: Dataset category name
            output_directory: Base output directory (kept for compatibility, but data goes to S3)
        """
        self.category = category
        # Note: output_directory parameter kept for compatibility but not used (data goes to S3)
        self.config_loader = ConfigLoader()
        self.validator = UploadValidator(category, self.config_loader)
        self.classifier = DataClassifier(category, self.config_loader)
        self.pipeline = UploadIngestionPipeline(
            category, output_directory, self.config_loader
        )
        self.s3_storage = S3Storage()

    def upload_file(
        self,
        file_path: Path,
        metadata: Optional[Dict] = None,
        classification: Optional[Dict] = None,
    ) -> Dict[str, Any]:
        """
        Upload a single file.

        Args:
            file_path: Path to file to upload
            metadata: Optional metadata dictionary
            classification: Optional classification override

        Returns:
            Dictionary with upload results
        """
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        logger.info(f"Uploading file: {file_path}")

        # Validate file
        is_valid, error = self.validator.validate_file_size(file_path)
        if not is_valid:
            raise ValueError(f"Validation failed: {error}")

        is_valid, error = self.validator.validate_file_format(file_path)
        if not is_valid:
            raise ValueError(f"Validation failed: {error}")

        is_valid, error = self.validator.validate_required_fields(file_path)
        if not is_valid:
            raise ValueError(f"Validation failed: {error}")

        # Classify file if auto_classify is enabled
        auto_classify = (
            self.config_loader.get_dataset_config(self.category)
            .get("classification", {})
            .get("auto_classify", True)
        )
        if auto_classify and classification is None:
            file_classification = self.classifier.classify_file(file_path)
            classification = file_classification

        # Upload file to S3 raw bucket
        s3_key = self.s3_storage.upload_file(
            file_path, self.category, "raw", file_path.name
        )
        logger.info(f"Uploaded file to S3: s3://{self.s3_storage.raw_bucket}/{s3_key}")

        # Create metadata entry
        from datetime import datetime

        result = {
            "file": f"s3://{self.s3_storage.raw_bucket}/{s3_key}",
            "s3_key": s3_key,
            "original_path": str(file_path),
            "size_bytes": file_path.stat().st_size,
            "classification": classification or {},
            "metadata": metadata or {},
            "uploaded_at": datetime.now().isoformat(),
        }

        return result

    def upload_directory(
        self,
        directory_path: Path,
        recursive: bool = False,
        metadata: Optional[Dict] = None,
    ) -> List[Dict[str, Any]]:
        """
        Upload all files in a directory.

        Args:
            directory_path: Path to directory
            recursive: Whether to recurse into subdirectories
            metadata: Optional metadata to apply to all files

        Returns:
            List of upload results
        """
        directory_path = Path(directory_path)
        if not directory_path.exists():
            raise FileNotFoundError(f"Directory not found: {directory_path}")

        results = []
        pattern = "**/*" if recursive else "*"

        for file_path in directory_path.glob(pattern):
            if file_path.is_file():
                try:
                    result = self.upload_file(file_path, metadata=metadata)
                    results.append(result)
                except Exception as e:
                    logger.error(f"Failed to upload {file_path}: {e}")
                    results.append(
                        {
                            "file": str(file_path),
                            "error": str(e),
                            "status": "failed",
                        }
                    )

        return results

    def process_upload(self, upload_results: List[Dict]) -> None:
        """
        Process upload results and trigger ingestion pipeline.

        Args:
            upload_results: List of upload result dictionaries
        """
        if not upload_results:
            logger.warning("No files were uploaded")
            return

        # Create ingested_files dict for metadata (use S3 keys)
        ingested_files = {}
        for r in upload_results:
            if "error" not in r:
                # Extract filename from S3 key or file path
                if "s3_key" in r:
                    filename = r["s3_key"].split("/")[-1]
                    ingested_files[filename] = r["file"]  # Full S3 path
                else:
                    filename = Path(r["file"]).name
                    ingested_files[filename] = r["file"]

        if ingested_files:
            # Get classification from first successful upload (if available)
            classification = None
            for result in upload_results:
                if "error" not in result and result.get("classification"):
                    classification = result["classification"]
                    break

            # Process uploaded files through pipeline
            self.pipeline.process_uploaded_files(
                ingested_files, classification=classification
            )

            logger.info(f"Successfully uploaded {len(ingested_files)} file(s)")
            logger.info(
                "Run classification pipeline: make classify cat={}".format(
                    self.category
                )
            )


@click.command()
@click.option("--category", "-c", required=True, help="Dataset category name")
@click.option(
    "--file", "-f", type=click.Path(exists=True), help="Single file to upload"
)
@click.option(
    "--directory", "-d", type=click.Path(exists=True), help="Directory to upload"
)
@click.option("--recursive", "-r", is_flag=True, help="Recurse into subdirectories")
@click.option("--metadata", "-m", help="JSON metadata string")
@click.option(
    "--metadata-file", type=click.Path(exists=True), help="Path to JSON metadata file"
)
@click.option("--classification", help="JSON classification override")
@click.option("--output-dir", default="data", help="Output directory (default: data)")
def main(
    category,
    file,
    directory,
    recursive,
    metadata,
    metadata_file,
    classification,
    output_dir,
):
    """Upload medical data files to the pipeline."""
    # Set upload method for tracking
    os.environ["UPLOAD_METHOD"] = "cli_upload"

    try:
        tool = UploadTool(category, output_dir)

        # Parse metadata
        parsed_metadata = {}
        if metadata:
            parsed_metadata = json.loads(metadata)
        elif metadata_file:
            with open(metadata_file, "r") as f:
                parsed_metadata = json.load(f)

        # Parse classification
        parsed_classification = None
        if classification:
            parsed_classification = json.loads(classification)

        # Upload files
        if file:
            result = tool.upload_file(
                Path(file),
                metadata=parsed_metadata,
                classification=parsed_classification,
            )
            results = [result]
        elif directory:
            results = tool.upload_directory(
                Path(directory), recursive=recursive, metadata=parsed_metadata
            )
        else:
            click.echo("Error: Must specify either --file or --directory")
            return

        # Process uploads
        tool.process_upload(results)

        click.echo(
            f"✅ Successfully uploaded {len([r for r in results if 'error' not in r])} file(s)"
        )

    except Exception as e:
        logger.error(f"Upload failed: {e}")
        click.echo(f"❌ Upload failed: {e}", err=True)
        raise click.Abort()


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Base ingestion class for data pipelines.

Provides common functionality for ingesting data from various sources
and formats (CSV, JSON, Parquet, Excel, PDF, API endpoints).
"""

import json
import logging
import os
import tempfile
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import pandas as pd
from dotenv import load_dotenv

from config.config_loader import ConfigLoader
from scripts.version_manager import VersionManager
from utils.s3_storage import S3Storage

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BaseIngestionPipeline(ABC):
    """Base class for data ingestion pipelines."""

    def __init__(
        self,
        category: str,
        output_directory: str = "data",
        config_loader: Optional[ConfigLoader] = None,
    ):
        """
        Initialize the ingestion pipeline.

        Args:
            category: Dataset category (e.g., 'symptom-data', 'medication-info')
            output_directory: Base output directory for data (kept for compatibility, but data goes to S3)
            config_loader: Optional ConfigLoader instance
        """
        self.category = category
        self.output_directory = Path(output_directory) / category
        # Keep local directories for temporary operations if needed
        self.output_directory.mkdir(parents=True, exist_ok=True)
        self.raw_data_directory = self.output_directory / "raw"
        self.raw_data_directory.mkdir(exist_ok=True)
        self.metadata_directory = self.output_directory / "metadata"
        self.metadata_directory.mkdir(exist_ok=True)
        self.config_loader = config_loader or ConfigLoader()
        try:
            self.dataset_config = self.config_loader.get_dataset_config(category)
        except ValueError:
            logger.warning(
                f"Configuration not found for category '{category}', using defaults"
            )
            self.dataset_config = {}
        # Initialize S3 storage
        self.s3_storage = S3Storage()
        self.version_manager = VersionManager(category, output_directory)

    def load_csv(self, file_path: Union[str, Path]) -> pd.DataFrame:
        """Load data from a CSV file."""
        logger.info(f"Loading CSV file: {file_path}")
        return pd.read_csv(file_path)

    def load_json(self, file_path: Union[str, Path]) -> Union[Dict, List]:
        """Load data from a JSON file."""
        logger.info(f"Loading JSON file: {file_path}")
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def load_parquet(self, file_path: Union[str, Path]) -> pd.DataFrame:
        """Load data from a Parquet file."""
        logger.info(f"Loading Parquet file: {file_path}")
        return pd.read_parquet(file_path)

    def load_excel(
        self, file_path: Union[str, Path], sheet_name: Optional[str] = None
    ) -> pd.DataFrame:
        """Load data from an Excel file."""
        logger.info(f"Loading Excel file: {file_path}")
        return pd.read_excel(file_path, sheet_name=sheet_name)

    def load_pdf(self, file_path: Union[str, Path]) -> str:
        """Extract text from a PDF file."""
        try:
            import pdfplumber
        except ImportError:
            raise ImportError(
                "pdfplumber is required for PDF processing. Install with: pip install pdfplumber"
            )

        logger.info(f"Extracting text from PDF: {file_path}")
        text_content = []
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    text_content.append(text)
        return "\n".join(text_content)

    def load_from_api(
        self, url: str, headers: Optional[Dict] = None
    ) -> Union[Dict, List]:
        """Load data from an API endpoint."""
        try:
            import requests
        except ImportError:
            raise ImportError(
                "requests is required for API calls. Install with: pip install requests"
            )

        logger.info(f"Fetching data from API: {url}")
        response = requests.get(url, headers=headers or {})
        response.raise_for_status()
        return response.json()

    def save_data(
        self,
        data: Union[pd.DataFrame, Dict, List, str],
        filename: str,
        format: str = "json",
    ) -> str:
        """
        Save data to S3 in the raw data bucket.

        Args:
            data: Data to save (DataFrame, dict, list, or string)
            filename: Output filename
            format: Output format ('json', 'csv', 'parquet', 'txt')

        Returns:
            S3 key path of saved file
        """
        # For DataFrames, we need to save to a temporary file first, then upload
        if isinstance(data, pd.DataFrame):
            with tempfile.NamedTemporaryFile(
                mode="w", suffix=f".{format}", delete=False
            ) as tmp_file:
                tmp_path = Path(tmp_file.name)
                if format == "json":
                    data.to_json(tmp_path, orient="records", indent=2)
                elif format == "csv":
                    data.to_csv(tmp_path, index=False)
                elif format == "parquet":
                    data.to_parquet(tmp_path, index=False)
                else:
                    raise ValueError(f"Unsupported format for DataFrame: {format}")

                # Upload to S3
                s3_key = self.s3_storage.upload_file(
                    tmp_path, self.category, "raw", filename
                )
                tmp_path.unlink()  # Clean up temp file
                logger.info(
                    f"Saved data to S3: s3://{self.s3_storage.raw_bucket}/{s3_key}"
                )
                return s3_key
        elif isinstance(data, (dict, list)):
            # Upload directly as JSON
            s3_key = self.s3_storage.upload_data(data, self.category, "raw", filename)
            logger.info(f"Saved data to S3: s3://{self.s3_storage.raw_bucket}/{s3_key}")
            return s3_key
        elif isinstance(data, str):
            if format == "txt":
                s3_key = self.s3_storage.upload_data(
                    data, self.category, "raw", filename
                )
                logger.info(
                    f"Saved data to S3: s3://{self.s3_storage.raw_bucket}/{s3_key}"
                )
                return s3_key
            else:
                raise ValueError(f"Cannot save string as {format}")
        else:
            raise ValueError(f"Cannot save {type(data)} as {format}")

    def create_metadata(
        self,
        ingested_files: Dict[str, str],
        description: str = "",
        version: Optional[str] = None,
        classification: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Create metadata file for ingested data with enhanced schema.

        Args:
            ingested_files: Dictionary mapping source names to file paths
            description: Description of the dataset
            version: Optional version string (e.g., "1.0.0")
            classification: Optional classification metadata
        """
        # Get classification from config if not provided (simplified schema)
        if classification is None:
            classification_config = self.dataset_config.get("classification", {})
            classification = {
                "primary_type": classification_config.get(
                    "primary_type", "unstructured_text"
                ),
                "secondary_type": classification_config.get(
                    "secondary_type", "unknown"
                ),
                "content_category": classification_config.get(
                    "content_category", "general"
                ),
            }

        # Get version info
        version_config = self.dataset_config.get("versioning", {})
        version_scheme = version_config.get("version_scheme", "semantic")

        # Get user info for provenance
        uploaded_by = os.getenv("USER") or os.getenv("USERNAME") or "unknown"
        uploaded_by_email = os.getenv("USER_EMAIL", "")

        metadata = {
            "ingestion_date": datetime.now().isoformat(),
            "pipeline_version": "2.0.0",
            "category": self.category,
            "version": version or "0.0.0",
            "version_scheme": version_scheme,
            "data_sources": list(ingested_files.keys()),
            "files": ingested_files,
            "total_sources": len(ingested_files),
            "description": description
            or self.dataset_config.get(
                "description", f"Data ingestion for {self.category}"
            ),
            "classification": classification,
            "upload_info": {
                "uploaded_at": datetime.now().isoformat(),
                "uploaded_by": uploaded_by,
                "uploaded_by_email": uploaded_by_email,
                "upload_method": os.getenv("UPLOAD_METHOD", "pipeline"),
            },
            "provenance": {
                "source": "pipeline_ingestion",
                "original_format": self._detect_file_formats(ingested_files),
                "transformations": ["ingested"],
                "lineage": [],
            },
            "storage": {
                "type": "s3",
                "raw_bucket": self.s3_storage.raw_bucket,
                "processed_bucket": self.s3_storage.processed_bucket,
            },
        }

        # Upload metadata to S3
        metadata_s3_key = self.s3_storage.upload_data(
            metadata, self.category, "metadata", "meta.json"
        )
        logger.info(
            f"Created metadata file in S3: s3://{self.s3_storage.processed_bucket}/{metadata_s3_key}"
        )

    def _detect_file_formats(self, ingested_files: Dict[str, str]) -> List[str]:
        """Detect file formats from ingested files."""
        formats = set()
        for file_path in ingested_files.values():
            # Handle both local paths and S3 keys
            if isinstance(file_path, str):
                if file_path.startswith("s3://") or "/" in file_path:
                    # Extract filename from S3 key or path
                    path = Path(file_path.split("/")[-1])
                else:
                    path = Path(file_path)
            else:
                path = Path(file_path)
            if path.suffix:
                formats.add(path.suffix.lstrip(".").lower())
        return sorted(list(formats))

    def process_uploaded_files(
        self,
        uploaded_files: Dict[str, str],
        classification: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Process files that were uploaded via upload tool.

        Args:
            uploaded_files: Dictionary mapping source names to file paths
            classification: Optional classification metadata
        """
        logger.info(
            f"Processing {len(uploaded_files)} uploaded file(s) for {self.category}..."
        )

        # Get or create version
        version_config = self.dataset_config.get("versioning", {})
        auto_increment = version_config.get("auto_increment", "minor")
        current_version = self.version_manager.get_current_version()

        if current_version is None:
            version = self.version_manager.create_version(
                version_type=auto_increment,
                change_summary="Initial data upload",
            )
        else:
            # Create new version for upload
            version = self.version_manager.create_version(
                version_type=auto_increment,
                change_summary=f"Uploaded {len(uploaded_files)} file(s)",
            )

        # Use provided classification or get from config
        if classification is None:
            classification_config = self.dataset_config.get("classification", {})
            classification = (
                {
                    "primary_type": classification_config.get(
                        "primary_type", "unstructured_text"
                    ),
                    "secondary_type": classification_config.get(
                        "secondary_type", "unknown"
                    ),
                    "content_category": classification_config.get(
                        "content_category", "general"
                    ),
                }
                if classification_config
                else None
            )

        # Create metadata
        self.create_metadata(
            uploaded_files,
            version=version,
            classification=classification,
        )

        logger.info(f"Successfully processed uploaded files. Version: {version}")

    @abstractmethod
    def ingest(self) -> Dict[str, str]:
        """
        Perform the actual data ingestion.

        Returns:
            Dictionary mapping source names to file paths of ingested data
        """
        pass

    def run(self) -> None:
        """Run the complete ingestion pipeline."""
        logger.info(f"Starting {self.category} data ingestion pipeline...")

        ingested_files = self.ingest()
        if not ingested_files:
            logger.warning("No data was ingested")
            return

        # Get or create version
        version_config = self.dataset_config.get("versioning", {})
        auto_increment = version_config.get("auto_increment", "minor")
        current_version = self.version_manager.get_current_version()

        if current_version is None:
            # Create initial version
            version = self.version_manager.create_version(
                version_type=auto_increment,
                change_summary="Initial data ingestion",
            )
        else:
            # Use existing version or create new one based on config
            version = current_version

        # Get classification from config (simplified - only primary_type, secondary_type, content_category)
        classification_config = self.dataset_config.get("classification", {})
        classification = (
            {
                "primary_type": classification_config.get(
                    "primary_type", "unstructured_text"
                ),
                "secondary_type": classification_config.get(
                    "secondary_type", "unknown"
                ),
                "content_category": classification_config.get(
                    "content_category", "general"
                ),
            }
            if classification_config
            else None
        )

        # Create metadata with version and classification
        self.create_metadata(
            ingested_files,
            version=version,
            classification=classification,
        )

        logger.info(f"{self.category} data ingestion pipeline completed successfully!")
        logger.info(f"Version: {version}")

#!/usr/bin/env python3
"""
Base ingestion class for data pipelines.

Provides common functionality for ingesting data from various sources
and formats (CSV, JSON, Parquet, Excel, PDF, API endpoints).
"""

import json
import logging
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import pandas as pd
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BaseIngestionPipeline(ABC):
    """Base class for data ingestion pipelines."""

    def __init__(self, category: str, output_directory: str = "data"):
        """
        Initialize the ingestion pipeline.

        Args:
            category: Dataset category (e.g., 'symptom-data', 'medication-info')
            output_directory: Base output directory for data
        """
        self.category = category
        self.output_directory = Path(output_directory) / category
        self.output_directory.mkdir(parents=True, exist_ok=True)
        self.raw_data_directory = self.output_directory / "raw"
        self.raw_data_directory.mkdir(exist_ok=True)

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

    def load_excel(self, file_path: Union[str, Path], sheet_name: Optional[str] = None) -> pd.DataFrame:
        """Load data from an Excel file."""
        logger.info(f"Loading Excel file: {file_path}")
        return pd.read_excel(file_path, sheet_name=sheet_name)

    def load_pdf(self, file_path: Union[str, Path]) -> str:
        """Extract text from a PDF file."""
        try:
            import pdfplumber
        except ImportError:
            raise ImportError("pdfplumber is required for PDF processing. Install with: pip install pdfplumber")

        logger.info(f"Extracting text from PDF: {file_path}")
        text_content = []
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    text_content.append(text)
        return "\n".join(text_content)

    def load_from_api(self, url: str, headers: Optional[Dict] = None) -> Union[Dict, List]:
        """Load data from an API endpoint."""
        try:
            import requests
        except ImportError:
            raise ImportError("requests is required for API calls. Install with: pip install requests")

        logger.info(f"Fetching data from API: {url}")
        response = requests.get(url, headers=headers or {})
        response.raise_for_status()
        return response.json()

    def save_data(
        self,
        data: Union[pd.DataFrame, Dict, List, str],
        filename: str,
        format: str = "json",
    ) -> Path:
        """
        Save data to a file in the raw data directory.

        Args:
            data: Data to save (DataFrame, dict, list, or string)
            filename: Output filename
            format: Output format ('json', 'csv', 'parquet', 'txt')

        Returns:
            Path to saved file
        """
        output_path = self.raw_data_directory / filename

        if format == "json":
            if isinstance(data, pd.DataFrame):
                data.to_json(output_path, orient="records", indent=2)
            elif isinstance(data, (dict, list)):
                with open(output_path, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2)
            else:
                raise ValueError(f"Cannot save {type(data)} as JSON")
        elif format == "csv":
            if isinstance(data, pd.DataFrame):
                data.to_csv(output_path, index=False)
            else:
                raise ValueError("CSV format requires pandas DataFrame")
        elif format == "parquet":
            if isinstance(data, pd.DataFrame):
                data.to_parquet(output_path, index=False)
            else:
                raise ValueError("Parquet format requires pandas DataFrame")
        elif format == "txt":
            if isinstance(data, str):
                with open(output_path, "w", encoding="utf-8") as f:
                    f.write(data)
            else:
                raise ValueError("TXT format requires string data")
        else:
            raise ValueError(f"Unsupported format: {format}")

        logger.info(f"Saved data to {output_path}")
        return output_path

    def create_metadata(self, ingested_files: Dict[str, str], description: str = "") -> None:
        """
        Create metadata file for ingested data.

        Args:
            ingested_files: Dictionary mapping source names to file paths
            description: Description of the dataset
        """
        metadata = {
            "ingestion_date": datetime.now().isoformat(),
            "pipeline_version": "2.0.0",
            "category": self.category,
            "data_sources": list(ingested_files.keys()),
            "files": ingested_files,
            "total_sources": len(ingested_files),
            "description": description or f"Data ingestion for {self.category}",
        }

        metadata_file_path = self.output_directory / "meta.json"
        with open(metadata_file_path, "w", encoding="utf-8") as metadata_file:
            json.dump(metadata, metadata_file, indent=2)

        logger.info(f"Created metadata file: {metadata_file_path}")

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

        # Create metadata
        self.create_metadata(ingested_files)

        logger.info(f"{self.category} data ingestion pipeline completed successfully!")


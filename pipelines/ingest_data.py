#!/usr/bin/env python3
"""
Generic data ingestion pipeline.

This pipeline ingests data from various sources for any category.
Extend BaseIngestionPipeline and implement the ingest() method to define
category-specific ingestion logic.
"""

import logging
import sys
from typing import Dict

from dotenv import load_dotenv

from pipelines.base_ingestion import BaseIngestionPipeline
from utils.logging_config import setup_logging

# Load environment variables
load_dotenv()

# Configure logging (centralized)
setup_logging()
logger = logging.getLogger(__name__)


class GenericIngestionPipeline(BaseIngestionPipeline):
    """Generic pipeline for ingesting healthcare data from various sources."""

    def __init__(self, category: str, output_directory: str = "data"):
        """
        Initialize the ingestion pipeline.

        Args:
            category: Dataset category (e.g., 'medical-dictionaries', 'clinical-data', 'reference-data', 'medical-conversations', 'epidemiology-data')
            output_directory: Base output directory for data
        """
        super().__init__(category=category, output_directory=output_directory)

    def ingest(self) -> Dict[str, str]:
        """
        Perform the actual data ingestion.

        This method should be overridden in category-specific implementations
        or configured via external data sources. For now, it returns an empty
        dictionary indicating no data was ingested.

        Returns:
            Dictionary mapping source names to file paths of ingested data
        """
        logger.info(f"No ingestion logic configured for category '{self.category}'")
        logger.info(
            "Implement ingest() method or use upload_tool.py to upload data files"
        )
        return {}


def main():
    """Main entry point for the data ingestion pipeline."""
    if len(sys.argv) < 2:
        logger.error("Usage: python pipelines/ingest_data.py <category>")
        sys.exit(1)

    category = sys.argv[1]
    pipeline = GenericIngestionPipeline(category=category)
    pipeline.run()


if __name__ == "__main__":
    main()

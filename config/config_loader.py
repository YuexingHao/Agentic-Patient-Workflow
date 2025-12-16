#!/usr/bin/env python3
"""
Configuration loader utility for data processing pipelines.

Loads and validates dataset configurations from YAML files.
"""

import logging
from pathlib import Path
from typing import Any, Dict, Optional

import yaml

from utils.logging_config import setup_logging

# Configure logging (centralized)
setup_logging()
logger = logging.getLogger(__name__)


class ConfigLoader:
    """Utility class for loading and managing dataset configurations."""

    def __init__(self, config_file: Optional[str] = None):
        """
        Initialize the configuration loader.

        Args:
            config_file: Path to configuration YAML file. Defaults to config/dataset_configs.yaml
        """
        if config_file is None:
            config_file = Path(__file__).parent / "dataset_configs.yaml"
        self.config_file = Path(config_file)
        self._config: Optional[Dict[str, Any]] = None

    def load(self) -> Dict[str, Any]:
        """
        Load configuration from YAML file.

        Returns:
            Dictionary containing dataset configurations
        """
        if self._config is not None:
            return self._config

        if not self.config_file.exists():
            raise FileNotFoundError(f"Configuration file not found: {self.config_file}")

        logger.info(f"Loading configuration from {self.config_file}")
        with open(self.config_file, "r", encoding="utf-8") as f:
            self._config = yaml.safe_load(f)

        if not self._config:
            raise ValueError("Configuration file is empty or invalid")

        return self._config

    def get_dataset_config(self, category: str) -> Dict[str, Any]:
        """
        Get configuration for a specific dataset category.

        Args:
            category: Dataset category name (e.g., 'medical-dictionaries', 'clinical-data', 'reference-data', 'medical-conversations', 'epidemiology-data')

        Returns:
            Configuration dictionary for the dataset category
        """
        config = self.load()
        datasets = config.get("datasets", {})

        if category not in datasets:
            available = ", ".join(datasets.keys())
            raise ValueError(
                f"Dataset category '{category}' not found. Available: {available}"
            )

        return datasets[category]

    def list_datasets(self) -> list[str]:
        """
        List all available dataset categories.

        Returns:
            List of dataset category names
        """
        config = self.load()
        return list(config.get("datasets", {}).keys())


if __name__ == "__main__":
    # This block is intentionally left minimal; richer examples live in the docs.
    loader = ConfigLoader()
    print("Available datasets:", loader.list_datasets())

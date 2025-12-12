#!/usr/bin/env python3
"""
Configuration loader utility for data processing pipelines.

Loads and validates dataset configurations from YAML files.
"""

import logging
from pathlib import Path
from typing import Any, Dict, Optional

import yaml

logging.basicConfig(level=logging.INFO)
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
            category: Dataset category name (e.g., 'symptom-data')

        Returns:
            Configuration dictionary for the dataset category
        """
        config = self.load()
        datasets = config.get("datasets", {})

        if category not in datasets:
            available = ", ".join(datasets.keys())
            raise ValueError(f"Dataset category '{category}' not found. Available: {available}")

        return datasets[category]

    def get_cleaning_rules(self, category: str) -> Dict[str, Any]:
        """
        Get cleaning rules for a specific dataset category.

        Args:
            category: Dataset category name

        Returns:
            Dictionary of cleaning rules
        """
        dataset_config = self.get_dataset_config(category)
        cleaning_config = dataset_config.get("cleaning", {})
        return cleaning_config.get("rules", {})

    def get_standardization_schema(self, category: str) -> Dict[str, Any]:
        """
        Get standardization schema for a specific dataset category.

        Args:
            category: Dataset category name

        Returns:
            Dictionary containing schema definition
        """
        dataset_config = self.get_dataset_config(category)
        standardization_config = dataset_config.get("standardization", {})
        return standardization_config.get("schema", {})

    def get_field_mapping(self, category: str) -> Dict[str, str]:
        """
        Get field mapping for a specific dataset category.

        Args:
            category: Dataset category name

        Returns:
            Dictionary mapping old field names to new field names
        """
        dataset_config = self.get_dataset_config(category)
        standardization_config = dataset_config.get("standardization", {})
        return standardization_config.get("field_mapping", {})

    def get_output_config(self, category: str) -> Dict[str, Any]:
        """
        Get output configuration for a specific dataset category.

        Args:
            category: Dataset category name

        Returns:
            Dictionary containing output configuration
        """
        dataset_config = self.get_dataset_config(category)
        return dataset_config.get("output", {})

    def get_classification_config(self, category: str) -> Dict[str, Any]:
        """
        Get classification configuration for a specific dataset category.

        Args:
            category: Dataset category name

        Returns:
            Dictionary containing classification configuration
        """
        dataset_config = self.get_dataset_config(category)
        return dataset_config.get("classification", {})

    def get_versioning_config(self, category: str) -> Dict[str, Any]:
        """
        Get versioning configuration for a specific dataset category.

        Args:
            category: Dataset category name

        Returns:
            Dictionary containing versioning configuration
        """
        dataset_config = self.get_dataset_config(category)
        return dataset_config.get("versioning", {})

    def list_datasets(self) -> list[str]:
        """
        List all available dataset categories.

        Returns:
            List of dataset category names
        """
        config = self.load()
        return list(config.get("datasets", {}).keys())


def load_config(config_file: Optional[str] = None) -> Dict[str, Any]:
    """
    Convenience function to load configuration.

    Args:
        config_file: Optional path to configuration file

    Returns:
        Configuration dictionary
    """
    loader = ConfigLoader(config_file)
    return loader.load()


def get_dataset_config(category: str, config_file: Optional[str] = None) -> Dict[str, Any]:
    """
    Convenience function to get dataset configuration.

    Args:
        category: Dataset category name
        config_file: Optional path to configuration file

    Returns:
        Dataset configuration dictionary
    """
    loader = ConfigLoader(config_file)
    return loader.get_dataset_config(category)


if __name__ == "__main__":
    # Example usage
    loader = ConfigLoader()
    print("Available datasets:", loader.list_datasets())
    print("\nSymptom data config:")
    print(yaml.dump(loader.get_dataset_config("symptom-data"), default_flow_style=False))


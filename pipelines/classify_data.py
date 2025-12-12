#!/usr/bin/env python3
"""
Data classification pipeline.

Automatically classifies medical data based on content analysis, file patterns,
and configuration. Uses rule-based classification with pattern matching.
"""

import logging
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from dotenv import load_dotenv

from config.config_loader import ConfigLoader
from utils.s3_storage import S3Storage

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataClassifier:
    """Classifies medical data based on content and metadata."""

    # Classification patterns for rule-based classification
    CLASSIFICATION_PATTERNS = {
        "medical_dictionaries": {
            "keywords": [
                "icd",
                "snomed",
                "rxnorm",
                "terminology",
                "code",
                "definition",
                "dictionary",
            ],
            "file_patterns": [
                r".*dictionary.*",
                r".*icd.*",
                r".*snomed.*",
                r".*code.*",
                r".*terminology.*",
            ],
        },
        "clinical_data": {
            "keywords": [
                "clinical note",
                "discharge",
                "progress note",
                "operative report",
                "diagnosis",
                "lab result",
                "vital sign",
                "test result",
            ],
            "file_patterns": [
                r".*note.*",
                r".*report.*",
                r".*clinical.*",
                r".*lab.*",
                r".*vital.*",
                r".*diagnosis.*",
            ],
        },
        "reference_data": {
            "keywords": [
                "guideline",
                "protocol",
                "textbook",
                "training",
                "education",
                "learning",
                "course",
                "best practice",
                "care pathway",
                "abstract",
                "methodology",
                "results",
                "conclusion",
                "citation",
                "reference",
                "paper",
                "study",
                "trial",
                "research",
                "article",
            ],
            "file_patterns": [
                r".*guideline.*",
                r".*protocol.*",
                r".*textbook.*",
                r".*training.*",
                r".*education.*",
                r".*paper.*",
                r".*research.*",
                r".*study.*",
                r".*article.*",
                r".*trial.*",
            ],
        },
        "medical_conversations": {
            "keywords": [
                "conversation",
                "dialogue",
                "transcript",
                "patient",
                "provider",
                "doctor",
                "nurse",
                "consultation",
            ],
            "file_patterns": [
                r".*conversation.*",
                r".*transcript.*",
                r".*dialogue.*",
                r".*consultation.*",
            ],
        },
        "epidemiology_data": {
            "keywords": [
                "surveillance",
                "outbreak",
                "prevalence",
                "incidence",
                "epidemiology",
                "population",
                "public health",
            ],
            "file_patterns": [
                r".*surveillance.*",
                r".*outbreak.*",
                r".*epidemiology.*",
                r".*prevalence.*",
                r".*incidence.*",
            ],
        },
    }

    # Valid classification values (for reference and potential validation)
    VALID_PRIMARY_TYPES = ["structured", "unstructured_text", "semi_structured"]
    VALID_SECONDARY_TYPES = [
        "medical_dictionaries",
        "clinical_data",
        "reference_data",
        "medical_conversations",
        "epidemiology_data",
        "unknown",
    ]
    VALID_CONTENT_CATEGORIES = {
        "medical_dictionaries": ["codes", "terminology", "general"],
        "clinical_data": ["test_results", "reports", "clinical_notes", "general"],
        "reference_data": [
            "guidelines_protocols",
            "drug_information",
            "educational_materials",
            "research_publications",
            "clinical_trials",
            "general",
        ],
        "medical_conversations": [
            "patient_interactions",
            "provider_interactions",
            "general",
        ],
        "epidemiology_data": [
            "surveillance",
            "public_health_reports",
            "statistics",
            "general",
        ],
    }

    # Content category detection patterns (mapped to secondary types)
    CONTENT_CATEGORY_PATTERNS = {
        "medical_dictionaries": {
            "codes": {
                "keywords": [
                    "icd",
                    "cpt",
                    "hcpcs",
                    "ndc",
                    "loinc",
                    "code",
                    "procedure code",
                    "diagnosis code",
                    "medication code",
                ],
                "file_patterns": [
                    r".*icd.*",
                    r".*code.*",
                    r".*cpt.*",
                    r".*hcpcs.*",
                    r".*ndc.*",
                    r".*loinc.*",
                ],
            },
            "terminology": {
                "keywords": [
                    "snomed",
                    "terminology",
                    "vocabulary",
                    "nomenclature",
                    "dictionary",
                    "definition",
                ],
                "file_patterns": [
                    r".*snomed.*",
                    r".*terminology.*",
                    r".*vocabulary.*",
                    r".*dictionary.*",
                ],
            },
        },
        "clinical_data": {
            "test_results": {
                "keywords": [
                    "lab",
                    "test result",
                    "vital sign",
                    "blood",
                    "urine",
                    "culture",
                    "vitals",
                ],
                "file_patterns": [r".*lab.*", r".*test.*", r".*vital.*", r".*result.*"],
            },
            "reports": {
                "keywords": [
                    "imaging",
                    "pathology",
                    "radiology",
                    "xray",
                    "mri",
                    "ct scan",
                    "ultrasound",
                    "biopsy",
                ],
                "file_patterns": [
                    r".*imaging.*",
                    r".*pathology.*",
                    r".*radiology.*",
                    r".*report.*",
                ],
            },
            "clinical_notes": {
                "keywords": [
                    "clinical note",
                    "discharge",
                    "progress note",
                    "operative",
                    "consultation note",
                    "history and physical",
                ],
                "file_patterns": [
                    r".*note.*",
                    r".*discharge.*",
                    r".*progress.*",
                    r".*operative.*",
                ],
            },
        },
        "reference_data": {
            "guidelines_protocols": {
                "keywords": [
                    "guideline",
                    "protocol",
                    "care pathway",
                    "best practice",
                    "decision support",
                    "algorithm",
                ],
                "file_patterns": [
                    r".*guideline.*",
                    r".*protocol.*",
                    r".*pathway.*",
                    r".*algorithm.*",
                ],
            },
            "drug_information": {
                "keywords": [
                    "drug interaction",
                    "medication",
                    "pharmaceutical",
                    "drug",
                    "prescription",
                ],
                "file_patterns": [r".*drug.*", r".*medication.*", r".*interaction.*"],
            },
            "educational_materials": {
                "keywords": [
                    "textbook",
                    "training",
                    "education",
                    "learning",
                    "course",
                    "curriculum",
                    "tutorial",
                ],
                "file_patterns": [
                    r".*textbook.*",
                    r".*training.*",
                    r".*education.*",
                    r".*course.*",
                ],
            },
            "research_publications": {
                "keywords": [
                    "research paper",
                    "journal article",
                    "case study",
                    "meta analysis",
                    "systematic review",
                    "publication",
                    "article",
                ],
                "file_patterns": [
                    r".*paper.*",
                    r".*article.*",
                    r".*study.*",
                    r".*publication.*",
                    r".*journal.*",
                ],
            },
            "clinical_trials": {
                "keywords": [
                    "clinical trial",
                    "trial protocol",
                    "study protocol",
                    "randomized",
                    "cohort study",
                ],
                "file_patterns": [r".*trial.*", r".*protocol.*"],
            },
        },
        "medical_conversations": {
            "patient_interactions": {
                "keywords": [
                    "patient",
                    "telemedicine",
                    "consultation",
                    "interview",
                    "dialogue",
                    "conversation",
                ],
                "file_patterns": [
                    r".*patient.*",
                    r".*telemedicine.*",
                    r".*consultation.*",
                    r".*interview.*",
                ],
            },
            "provider_interactions": {
                "keywords": [
                    "provider consultation",
                    "call center",
                    "provider to provider",
                    "peer consultation",
                ],
                "file_patterns": [r".*provider.*", r".*call.*", r".*peer.*"],
            },
        },
        "epidemiology_data": {
            "surveillance": {
                "keywords": [
                    "surveillance",
                    "outbreak",
                    "epidemic",
                    "pandemic",
                    "disease tracking",
                ],
                "file_patterns": [
                    r".*surveillance.*",
                    r".*outbreak.*",
                    r".*epidemic.*",
                ],
            },
            "public_health_reports": {
                "keywords": [
                    "public health report",
                    "health report",
                    "epidemiology report",
                ],
                "file_patterns": [
                    r".*public.*health.*report.*",
                    r".*epidemiology.*report.*",
                ],
            },
            "statistics": {
                "keywords": [
                    "population statistics",
                    "health trends",
                    "prevalence",
                    "incidence",
                    "demographics",
                ],
                "file_patterns": [
                    r".*statistic.*",
                    r".*trend.*",
                    r".*prevalence.*",
                    r".*incidence.*",
                ],
            },
        },
    }

    def __init__(self, category: str, config_loader: Optional[ConfigLoader] = None):
        """
        Initialize the data classifier.

        Args:
            category: Dataset category name
            config_loader: Optional ConfigLoader instance
        """
        self.category = category
        self.config_loader = config_loader or ConfigLoader()
        try:
            self.dataset_config = self.config_loader.get_dataset_config(category)
        except ValueError:
            logger.warning(
                f"Configuration not found for category '{category}', using defaults"
            )
            self.dataset_config = {}

    def classify_file(
        self, file_path: Path, content_preview: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Classify a single file based on filename, path, and content.

        Args:
            file_path: Path to the file
            content_preview: Optional preview of file content for analysis

        Returns:
            Classification dictionary
        """
        filename = file_path.name.lower()
        file_extension = file_path.suffix.lower().lstrip(".")

        # Start with default classification from config
        classification = self._get_default_classification()

        # Rule-based classification based on filename and extension
        classification.update(self._classify_by_filename(filename, file_extension))

        # Content-based classification if preview available
        if content_preview:
            classification.update(self._classify_by_content(content_preview))

        # Override with explicit config if present
        config_classification = self.dataset_config.get("classification", {})
        if config_classification:
            classification.update(
                {k: v for k, v in config_classification.items() if v is not None}
            )

        return classification

    def _get_default_classification(self) -> Dict[str, Any]:
        """Get default classification from config or use sensible defaults."""
        config_classification = self.dataset_config.get("classification", {})
        return {
            "primary_type": config_classification.get(
                "primary_type", "unstructured_text"
            ),
            "secondary_type": config_classification.get("secondary_type", "unknown"),
            "content_category": config_classification.get(
                "content_category", "general"
            ),
        }

    def _classify_by_filename(self, filename: str, extension: str) -> Dict[str, Any]:
        """Classify based on filename patterns."""
        classification_updates = {}

        # Determine primary type based on extension
        if extension in ["csv", "parquet", "xlsx", "xls"]:
            classification_updates["primary_type"] = "structured"
        elif extension in ["pdf", "txt", "docx"]:
            classification_updates["primary_type"] = "unstructured_text"
        elif extension in ["json", "xml"]:
            # Could be either, need content analysis
            classification_updates["primary_type"] = "semi_structured"

        # Determine secondary type based on filename patterns
        detected_secondary_type = None
        for secondary_type, patterns in self.CLASSIFICATION_PATTERNS.items():
            if any(
                re.search(pattern, filename, re.IGNORECASE)
                for pattern in patterns["file_patterns"]
            ):
                classification_updates["secondary_type"] = secondary_type
                detected_secondary_type = secondary_type
                break

        # Determine content category based on filename patterns (if secondary type was detected)
        if (
            detected_secondary_type
            and detected_secondary_type in self.CONTENT_CATEGORY_PATTERNS
        ):
            for content_category, patterns in self.CONTENT_CATEGORY_PATTERNS[
                detected_secondary_type
            ].items():
                if any(
                    re.search(pattern, filename, re.IGNORECASE)
                    for pattern in patterns["file_patterns"]
                ):
                    classification_updates["content_category"] = content_category
                    break

        return classification_updates

    def _classify_by_content(self, content_preview: str) -> Dict[str, Any]:
        """Classify based on content analysis."""
        content_lower = content_preview.lower()
        classification_updates = {}

        # Check for secondary type keywords
        detected_secondary_type = None
        for secondary_type, patterns in self.CLASSIFICATION_PATTERNS.items():
            keyword_matches = sum(
                1 for keyword in patterns["keywords"] if keyword in content_lower
            )
            if keyword_matches >= 2:  # At least 2 keyword matches
                classification_updates["secondary_type"] = secondary_type
                detected_secondary_type = secondary_type
                break

        # Check for content category keywords (if secondary type was detected)
        if (
            detected_secondary_type
            and detected_secondary_type in self.CONTENT_CATEGORY_PATTERNS
        ):
            best_match = None
            best_score = 0
            for content_category, patterns in self.CONTENT_CATEGORY_PATTERNS[
                detected_secondary_type
            ].items():
                keyword_matches = sum(
                    1 for keyword in patterns["keywords"] if keyword in content_lower
                )
                if keyword_matches > best_score:
                    best_score = keyword_matches
                    best_match = content_category
            if best_match and best_score >= 1:  # At least 1 keyword match
                classification_updates["content_category"] = best_match

        return classification_updates

    def classify_directory(self, directory: Path) -> Dict[str, Dict[str, Any]]:
        """
        Classify all files in a directory.

        Args:
            directory: Directory path to classify

        Returns:
            Dictionary mapping filenames to classifications
        """
        directory = Path(directory)
        if not directory.exists():
            raise ValueError(f"Directory does not exist: {directory}")

        classifications = {}
        for file_path in directory.iterdir():
            if file_path.is_file():
                try:
                    # Read a preview of the file for content analysis
                    content_preview = self._read_file_preview(file_path)
                    classifications[file_path.name] = self.classify_file(
                        file_path, content_preview
                    )
                except Exception as e:
                    logger.warning(f"Failed to classify {file_path}: {e}")
                    classifications[file_path.name] = self._get_default_classification()

        return classifications

    def _read_file_preview(self, file_path: Path, max_bytes: int = 5000) -> str:
        """Read a preview of file content for classification."""
        try:
            if file_path.suffix.lower() == ".json":
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read(max_bytes)
                    return content
            elif file_path.suffix.lower() in [".txt", ".csv"]:
                with open(file_path, "r", encoding="utf-8") as f:
                    return f.read(max_bytes)
            elif file_path.suffix.lower() == ".pdf":
                # For PDF, we'd need pdfplumber, but skip for now to avoid dependency
                return ""
            else:
                # Try to read as text
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    return f.read(max_bytes)
        except Exception as e:
            logger.warning(f"Could not read preview from {file_path}: {e}")
            return ""


class DataClassificationPipeline:
    """Pipeline for classifying ingested data."""

    def __init__(self, category: str, data_directory: str = "data"):
        """
        Initialize the classification pipeline.

        Args:
            category: Dataset category name
            data_directory: Base data directory (kept for compatibility, but data is in S3)
        """
        self.category = category
        self.data_directory = Path(data_directory) / category
        # Keep local directories for temporary operations if needed
        self.raw_data_directory = self.data_directory / "raw"
        self.raw_data_directory.mkdir(parents=True, exist_ok=True)
        self.metadata_directory = self.data_directory / "metadata"
        self.metadata_directory.mkdir(parents=True, exist_ok=True)
        self.classifier = DataClassifier(category)
        self.s3_storage = S3Storage()

    def run(self) -> None:
        """Run the classification pipeline."""
        logger.info(f"Starting classification pipeline for {self.category}...")

        # List files in S3 raw bucket
        raw_files = self.s3_storage.list_files(self.category, "raw")
        if not raw_files:
            logger.warning(f"No files found in S3 for category {self.category}")
            return

        # Classify all files from S3
        classifications = {}
        for filename in raw_files:
            try:
                # Download file temporarily for classification
                import tempfile

                with tempfile.NamedTemporaryFile(delete=False) as tmp_file:
                    tmp_path = Path(tmp_file.name)
                    self.s3_storage.download_file(
                        self.category, "raw", filename, tmp_path
                    )

                    # Read preview for content-based classification
                    content_preview = self.classifier._read_file_preview(tmp_path)
                    classification = self.classifier.classify_file(
                        tmp_path, content_preview
                    )
                    classifications[filename] = classification

                    tmp_path.unlink()  # Clean up
            except Exception as e:
                logger.warning(f"Failed to classify {filename}: {e}")
                classifications[filename] = (
                    self.classifier._get_default_classification()
                )

        if not classifications:
            logger.warning("No files were classified")
            return

        # Save classification results to S3
        self.s3_storage.upload_data(
            classifications, self.category, "metadata", "classifications.json"
        )
        logger.info(f"Classified {len(classifications)} files")
        logger.info("Classification results saved to S3")

        # Update main metadata file with classification summary
        self._update_metadata(classifications)

    def _update_metadata(self, classifications: Dict[str, Dict[str, Any]]) -> None:
        """Update the main metadata file with classification information."""
        # Load existing metadata from S3
        if not self.s3_storage.file_exists(self.category, "metadata", "meta.json"):
            logger.warning(
                f"Metadata file not found in S3 for category {self.category}"
            )
            return

        metadata = self.s3_storage.download_data(self.category, "metadata", "meta.json")

        # Add classification summary
        if classifications:
            # Get the most common classification (for summary)
            primary_types = [
                c.get("primary_type", "unknown") for c in classifications.values()
            ]
            secondary_types = [
                c.get("secondary_type", "unknown") for c in classifications.values()
            ]

            metadata["classification"] = {
                "summary": {
                    "primary_type": (
                        max(set(primary_types), key=primary_types.count)
                        if primary_types
                        else "unknown"
                    ),
                    "secondary_type": (
                        max(set(secondary_types), key=secondary_types.count)
                        if secondary_types
                        else "unknown"
                    ),
                    "total_files": len(classifications),
                },
                "files": classifications,
            }
            metadata["classification_date"] = datetime.now().isoformat()

        # Save updated metadata to S3
        self.s3_storage.upload_data(metadata, self.category, "metadata", "meta.json")
        logger.info("Updated metadata file in S3")


def main():
    """Main entry point for the classification pipeline."""
    import sys

    if len(sys.argv) < 2:
        print("Usage: python pipelines/classify_data.py <category>")
        sys.exit(1)

    category = sys.argv[1]
    pipeline = DataClassificationPipeline(category)
    pipeline.run()


if __name__ == "__main__":
    main()

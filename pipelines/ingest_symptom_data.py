#!/usr/bin/env python3
"""
Symptom data ingestion pipeline.

This pipeline ingests symptom-related data from various sources including:
- Medical literature
- Clinical guidelines
- Patient symptom databases
- ICD-10 codes and descriptions
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SymptomDataIngestionPipeline:
    """Pipeline for ingesting symptom-related healthcare data."""

    def __init__(self, symptom_data_output_directory: str = "data/symptom-data"):
        self.symptom_data_output_directory = Path(symptom_data_output_directory)
        self.symptom_data_output_directory.mkdir(parents=True, exist_ok=True)
        self.raw_data_directory = self.symptom_data_output_directory / "raw"
        self.raw_data_directory.mkdir(exist_ok=True)

    def ingest_icd10_symptoms(self) -> Dict[str, Any]:
        """Ingest ICD-10 symptom codes and descriptions."""
        logger.info("Ingesting ICD-10 symptom data...")

        # This would typically fetch from a real API or database
        # For now, creating sample data
        icd10_data = {
            "R50.9": "Fever, unspecified",
            "R51.9": "Headache, unspecified",
            "R52.9": "Pain, unspecified",
            "R53.83": "Other fatigue",
            "R55": "Syncope and collapse",
            "R56.9": "Unspecified convulsions",
            "R57.9": "Shock, unspecified",
            "R58": "Hemorrhage, not elsewhere classified",
            "R59.9": "Enlarged lymph nodes, unspecified",
            "R60.9": "Edema, unspecified",
        }

        # Save ICD-10 data to JSON file
        icd10_symptoms_file_path = self.raw_data_directory / "icd10_symptoms.json"
        with open(icd10_symptoms_file_path, "w") as healthcare_data_file:
            json.dump(icd10_data, healthcare_data_file, indent=2)

        logger.info(f"Saved ICD-10 data to {icd10_symptoms_file_path}")
        return {"icd10_symptoms": str(icd10_symptoms_file_path)}

    def ingest_common_symptoms(self) -> Dict[str, Any]:
        """Ingest common symptom descriptions and presentations."""
        logger.info("Ingesting common symptoms data...")

        common_symptoms = [
            {
                "symptom": "fever",
                "description": "Elevated body temperature above normal range",
                "common_causes": ["infection", "inflammation", "heat exposure"],
                "severity_levels": ["mild", "moderate", "high", "critical"],
            },
            {
                "symptom": "headache",
                "description": "Pain in the head or upper neck",
                "common_causes": ["tension", "migraine", "dehydration", "eye strain"],
                "severity_levels": ["mild", "moderate", "severe", "debilitating"],
            },
            {
                "symptom": "cough",
                "description": "Sudden expulsion of air from the lungs",
                "common_causes": ["respiratory infection", "allergies", "irritants"],
                "severity_levels": ["mild", "moderate", "severe", "persistent"],
            },
        ]

        # Save common symptoms data to JSON file
        common_symptoms_file_path = self.raw_data_directory / "common_symptoms.json"
        with open(common_symptoms_file_path, "w") as symptoms_data_file:
            json.dump(common_symptoms, symptoms_data_file, indent=2)

        logger.info(f"Saved common symptoms data to {common_symptoms_file_path}")
        return {"common_symptoms": str(common_symptoms_file_path)}

    def ingest_symptom_guidelines(self) -> Dict[str, Any]:
        """Ingest clinical guidelines for symptom assessment."""
        logger.info("Ingesting symptom assessment guidelines...")

        guidelines = {
            "fever_assessment": {
                "temperature_thresholds": {
                    "normal": "< 100.4°F (38°C)",
                    "low_grade": "100.4-102.2°F (38-39°C)",
                    "high": "> 102.2°F (39°C)",
                    "critical": "> 104°F (40°C)",
                },
                "red_flags": [
                    "Fever lasting more than 3 days",
                    "Fever with severe headache",
                    "Fever with rash",
                    "Fever with neck stiffness",
                ],
            },
            "headache_assessment": {
                "red_flags": [
                    "Sudden severe headache",
                    "Headache with fever and neck stiffness",
                    "Headache with confusion or altered mental status",
                    "Headache following head injury",
                ]
            },
        }

        # Save clinical guidelines data to JSON file
        clinical_guidelines_file_path = self.raw_data_directory / "symptom_guidelines.json"
        with open(clinical_guidelines_file_path, "w") as guidelines_data_file:
            json.dump(guidelines, guidelines_data_file, indent=2)

        logger.info(f"Saved symptom guidelines to {clinical_guidelines_file_path}")
        return {"symptom_guidelines": str(clinical_guidelines_file_path)}

    def create_metadata(self, ingested_healthcare_files: Dict[str, str]) -> None:
        """Create metadata file for ingested data."""
        metadata = {
            "ingestion_date": datetime.now().isoformat(),
            "pipeline_version": "1.0.0",
            "data_sources": list(ingested_healthcare_files.keys()),
            "files": ingested_healthcare_files,
            "total_records": sum(len(ingested_healthcare_files) for _ in ingested_healthcare_files),
            "category": "symptom-data",
            "description": "Symptom-related healthcare data including ICD-10 codes, common symptoms, and clinical guidelines",
        }

        metadata_file_path = self.symptom_data_output_directory / "meta.json"
        with open(metadata_file_path, "w") as metadata_file:
            json.dump(metadata, metadata_file, indent=2)

        logger.info(f"Created metadata file: {metadata_file_path}")

    def run(self) -> None:
        """Run the complete ingestion pipeline."""
        logger.info("Starting symptom data ingestion pipeline...")

        ingested_healthcare_files = {}

        # Ingest different types of symptom data
        ingested_healthcare_files.update(self.ingest_icd10_symptoms())
        ingested_healthcare_files.update(self.ingest_common_symptoms())
        ingested_healthcare_files.update(self.ingest_symptom_guidelines())

        # Create metadata
        self.create_metadata(ingested_healthcare_files)

        logger.info("Symptom data ingestion pipeline completed successfully!")


def main():
    """Main entry point for the symptom data ingestion pipeline."""
    symptom_ingestion_pipeline = SymptomDataIngestionPipeline()
    symptom_ingestion_pipeline.run()


if __name__ == "__main__":
    main()

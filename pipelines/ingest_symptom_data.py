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
from pathlib import Path
from typing import Dict

from dotenv import load_dotenv

from pipelines.base_ingestion import BaseIngestionPipeline

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SymptomDataIngestionPipeline(BaseIngestionPipeline):
    """Pipeline for ingesting symptom-related healthcare data."""

    def __init__(self, output_directory: str = "data"):
        """Initialize the symptom data ingestion pipeline."""
        super().__init__(category="symptom-data", output_directory=output_directory)

    def ingest_icd10_symptoms(self) -> Dict[str, str]:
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
        file_path = self.save_data(icd10_data, "icd10_symptoms.json", format="json")
        return {"icd10_symptoms": str(file_path)}

    def ingest_common_symptoms(self) -> Dict[str, str]:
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
        file_path = self.save_data(common_symptoms, "common_symptoms.json", format="json")
        return {"common_symptoms": str(file_path)}

    def ingest_symptom_guidelines(self) -> Dict[str, str]:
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
        file_path = self.save_data(guidelines, "symptom_guidelines.json", format="json")
        return {"symptom_guidelines": str(file_path)}

    def ingest(self) -> Dict[str, str]:
        """Perform the actual data ingestion."""
        ingested_files = {}

        # Ingest different types of symptom data
        ingested_files.update(self.ingest_icd10_symptoms())
        ingested_files.update(self.ingest_common_symptoms())
        ingested_files.update(self.ingest_symptom_guidelines())

        return ingested_files


def main():
    """Main entry point for the symptom data ingestion pipeline."""
    pipeline = SymptomDataIngestionPipeline()
    pipeline.run()


if __name__ == "__main__":
    main()

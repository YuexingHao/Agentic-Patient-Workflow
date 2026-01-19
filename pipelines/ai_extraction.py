#!/usr/bin/env python3
"""
AI-powered extraction pipeline for processing uploaded files.

Extracts and classifies data items from files using OpenAI, then stores
them in MongoDB according to the schemas.
"""

import logging
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv

from config.mongodb_schemas import (
    create_document_template,
    validate_document,
)
from utils.ai_extractor import AIExtractor
from utils.data_quality import (
    DeduplicationChecker,
    EnhancedValidator,
    ReviewWorkflow,
)
from utils.logging_config import setup_logging
from utils.mongodb_storage import MongoDBStorage
from utils.s3_storage import S3Storage

# Load environment variables
load_dotenv()

# Configure logging (centralized)
setup_logging()
logger = logging.getLogger(__name__)


class AIExtractionPipeline:
    """Pipeline for AI-powered data extraction and storage."""

    def __init__(
        self,
        upload_category: str,
        ai_extractor: Optional[AIExtractor] = None,
        mongodb_storage: Optional[MongoDBStorage] = None,
        s3_storage: Optional[S3Storage] = None,
    ):
        """
        Initialize AI extraction pipeline.

        Args:
            upload_category: Upload category (determines collection and prompts)
            ai_extractor: Optional AI extractor instance
            mongodb_storage: Optional MongoDB storage instance
            s3_storage: Optional S3 storage instance
        """
        self.upload_category = upload_category
        try:
            self.ai_extractor = ai_extractor or AIExtractor()
        except Exception as e:
            logger.error(f"Failed to initialize AI extractor: {e}")
            raise ValueError(f"AI extractor initialization failed: {e}")
        
        try:
            self.mongodb_storage = mongodb_storage or MongoDBStorage()
        except Exception as e:
            logger.error(f"Failed to initialize MongoDB storage: {e}")
            raise ValueError(f"MongoDB storage initialization failed: {e}")
        
        try:
            self.s3_storage = s3_storage or S3Storage()
        except Exception as e:
            logger.error(f"Failed to initialize S3 storage: {e}")
            raise ValueError(f"S3 storage initialization failed: {e}")

    def process_file(self, s3_key: str) -> Dict[str, Any]:
        """
        Process a file from S3: extract data items and store in MongoDB.

        Args:
            s3_key: S3 key of the file to process

        Returns:
            Dictionary with processing results:
            {
                "success": bool,
                "items_extracted": int,
                "items_stored": int,
                "errors": List[str],
                "processing_time_seconds": float
            }
        """
        import time

        start_time = time.time()
        errors = []
        items_extracted = 0
        items_stored = 0

        try:
            logger.info(f"Processing file: {s3_key} for category: {self.upload_category}")

            # Step 1: Download file from S3
            temp_path = self._download_file(s3_key)

            try:
                # Step 2: Extract file content
                file_content = self._extract_file_content(temp_path)
                filename = Path(s3_key).name

                # Check if file is empty
                if not file_content or not file_content.strip():
                    logger.warning(f"File {s3_key} is empty or contains no extractable content")
                    return {
                        "success": False,
                        "items_extracted": 0,
                        "items_stored": 0,
                        "errors": ["File is empty or contains no extractable content"],
                        "processing_time_seconds": time.time() - start_time,
                    }

                # Step 3: Classify document before extraction
                classification = self.ai_extractor.classify_document(
                    file_content=file_content,
                    upload_category=self.upload_category,
                    filename=filename,
                )
                classification_hint = (
                    f"primary_type={classification.get('primary_type')}, "
                    f"content_category={classification.get('content_category')}"
                )

                # Step 4: Extract data items using AI
                data_items = self.ai_extractor.extract_with_retry(
                    file_content=file_content,
                    upload_category=self.upload_category,
                    filename=filename,
                    classification_hint=classification_hint,
                )
                items_extracted = len(data_items)
                
                # Check if AI extracted any items
                if items_extracted == 0:
                    logger.warning(f"AI extracted no data items from {s3_key}")
                    return {
                        "success": False,
                        "items_extracted": 0,
                        "items_stored": 0,
                        "errors": ["No data items could be extracted from file"],
                        "processing_time_seconds": time.time() - start_time,
                    }

                logger.info(f"AI extracted {items_extracted} data items from {s3_key}")

                # Step 4: Process and store each data item
                duplicates_found = 0
                validation_errors = 0
                
                for item in data_items:
                    try:
                        # Prepare document
                        document = self._prepare_document(item, s3_key, filename)

                        # Add review workflow fields
                        document = ReviewWorkflow.add_review_fields(document)

                        # Add normalized search text
                        document["search_text"] = self._build_search_text(document)

                        # Enhanced validation
                        is_valid, validation_error_list = EnhancedValidator.validate_document(
                            self.upload_category, document
                        )
                        if not is_valid:
                            validation_errors += 1
                            error_msg = "; ".join(validation_error_list)
                            errors.append(f"Validation failed for item: {error_msg}")
                            logger.warning(f"Validation failed: {error_msg}")

                            # Reject invalid documents (do not store)
                            continue

                        # Check for duplicates
                        duplicates = DeduplicationChecker.find_duplicates(
                            self.mongodb_storage,
                            self.upload_category,
                            document,
                            similarity_threshold=0.85,
                        )
                        
                        if duplicates:
                            duplicates_found += len(duplicates)
                            # Store duplicate info in document
                            document["duplicate_info"] = {
                                "potential_duplicates": [
                                    {
                                        "document_id": str(dup["document"].get("_id", "")),
                                        "similarity": dup["similarity"],
                                        "match_type": dup["match_type"],
                                    }
                                    for dup in duplicates[:5]  # Limit to top 5
                                ],
                                "duplicate_count": len(duplicates),
                            }
                            document["review"]["status"] = "needs_review"
                            logger.info(
                                f"Found {len(duplicates)} potential duplicate(s) for item"
                            )

                        # Store in MongoDB
                        self.mongodb_storage.insert_document(
                            self.upload_category, document
                        )
                        items_stored += 1

                    except Exception as e:
                        error_msg = f"Failed to store item: {str(e)}"
                        errors.append(error_msg)
                        logger.error(error_msg)

                processing_time = time.time() - start_time

                logger.info(
                    f"Processing complete: {items_stored}/{items_extracted} items stored "
                    f"in {processing_time:.2f}s"
                )

                return {
                    "success": items_stored > 0,
                    "items_extracted": items_extracted,
                    "items_stored": items_stored,
                    "validation_errors": validation_errors,
                    "duplicates_found": duplicates_found,
                    "errors": errors,
                    "processing_time_seconds": processing_time,
                }

            finally:
                # Clean up temp file
                if temp_path.exists():
                    temp_path.unlink()

        except Exception as e:
            processing_time = time.time() - start_time
            error_msg = f"Processing failed: {str(e)}"
            logger.error(error_msg)
            return {
                "success": False,
                "items_extracted": items_extracted,
                "items_stored": items_stored,
                "errors": [error_msg] + errors,
                "processing_time_seconds": processing_time,
            }

    def _download_file(self, s3_key: str) -> Path:
        """
        Download file from S3 to temporary location.

        Args:
            s3_key: S3 key of the file

        Returns:
            Path to temporary file
        """
        # Extract category from S3 key (format: category/raw/filename)
        parts = s3_key.split("/")
        if len(parts) >= 3:
            category = parts[0]
            filename = parts[-1]
        else:
            # Fallback: use upload_category
            category = self.upload_category
            filename = parts[-1]

        # Create temp file
        temp_file = tempfile.NamedTemporaryFile(
            delete=False, suffix=Path(filename).suffix
        )
        temp_path = Path(temp_file.name)
        temp_file.close()

        # Download from S3
        self.s3_storage.download_file(
            category=category,
            data_type="raw",
            filename=filename,
            local_path=temp_path,
        )

        logger.debug(f"Downloaded {s3_key} to {temp_path}")
        return temp_path

    def _extract_file_content(self, file_path: Path) -> str:
        """
        Extract text content from file.

        Args:
            file_path: Path to file

        Returns:
            Extracted text content
        """
        suffix = file_path.suffix.lower()

        if suffix == ".pdf":
            return self._extract_pdf(file_path)
        elif suffix == ".txt":
            return self._extract_text(file_path)
        elif suffix == ".json":
            return self._extract_json(file_path)
        elif suffix == ".csv":
            return self._extract_csv(file_path)
        elif suffix in [".docx", ".doc"]:
            return self._extract_docx(file_path)
        else:
            # Try text extraction as fallback
            logger.warning(f"Unknown file type {suffix}, attempting text extraction")
            return self._extract_text(file_path)

    def _extract_pdf(self, file_path: Path) -> str:
        """Extract text from PDF file."""
        try:
            import pdfplumber

            text_parts = []
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    text = page.extract_text()
                    if text:
                        text_parts.append(text)
            return "\n\n".join(text_parts)
        except ImportError:
            logger.error("pdfplumber not installed. Install with: pip install pdfplumber")
            raise
        except Exception as e:
            logger.error(f"Failed to extract PDF: {e}")
            raise

    def _extract_text(self, file_path: Path) -> str:
        """Extract text from plain text file."""
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                return f.read()
        except Exception as e:
            logger.error(f"Failed to extract text: {e}")
            raise

    def _extract_json(self, file_path: Path) -> str:
        """Extract and format JSON file."""
        try:
            import json

            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            # Convert to formatted string for AI processing
            return json.dumps(data, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Failed to extract JSON: {e}")
            raise

    def _extract_csv(self, file_path: Path) -> str:
        """Extract and format CSV file."""
        try:
            import pandas as pd

            df = pd.read_csv(file_path)
            # Convert to formatted string for AI processing
            return df.to_string(index=False)
        except Exception as e:
            logger.error(f"Failed to extract CSV: {e}")
            raise

    def _extract_docx(self, file_path: Path) -> str:
        """Extract text from DOCX file."""
        try:
            from docx import Document

            doc = Document(file_path)
            text_parts = [paragraph.text for paragraph in doc.paragraphs]
            return "\n".join(text_parts)
        except ImportError:
            logger.error(
                "python-docx not installed. Install with: pip install python-docx"
            )
            raise
        except Exception as e:
            logger.error(f"Failed to extract DOCX: {e}")
            raise

    def _prepare_document(
        self, item: Dict[str, Any], s3_key: str, filename: str
    ) -> Dict[str, Any]:
        """
        Prepare document for MongoDB storage.

        Args:
            item: Extracted data item from AI
            s3_key: S3 key of source file
            filename: Original filename

        Returns:
            Prepared document with all required fields
        """
        from datetime import datetime

        # Start with template
        document = create_document_template(self.upload_category, s3_key)

        # Update with AI-extracted data
        document.update(item)

        # Ensure metadata is properly set
        if "metadata" not in document:
            document["metadata"] = {}

        # Update metadata with processing info
        document["metadata"].update(
            {
                "processed_at": datetime.now().isoformat(),
                "original_filename": filename,
                "extraction_confidence": item.get("metadata", {}).get(
                    "extraction_confidence", 0.0
                ),
            }
        )

        # Ensure required fields are present
        document["source_file"] = s3_key
        document["upload_category"] = self.upload_category
        document["secondary_type"] = self.upload_category.replace("-", "_")

        return document

    def _build_search_text(self, document: Dict[str, Any]) -> str:
        """Flatten document into a searchable text string."""
        parts: List[str] = []

        def walk(value: Any) -> None:
            if value is None:
                return
            if isinstance(value, str):
                parts.append(value)
                return
            if isinstance(value, (int, float, bool)):
                parts.append(str(value))
                return
            if isinstance(value, dict):
                for item in value.values():
                    walk(item)
                return
            if isinstance(value, list):
                for item in value:
                    walk(item)
                return

        walk(document)
        combined = " ".join(parts)
        return combined[:50000]


def process_file(
    s3_key: str, upload_category: str
) -> Dict[str, Any]:
    """
    Convenience function to process a file.

    Args:
        s3_key: S3 key of the file to process
        upload_category: Upload category

    Returns:
        Processing results dictionary
    """
    pipeline = AIExtractionPipeline(upload_category)
    return pipeline.process_file(s3_key)

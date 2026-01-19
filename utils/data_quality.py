#!/usr/bin/env python3
"""
Data quality utilities for validation, deduplication, and review workflow.

Provides enhanced validation, duplicate detection, and review tracking.
"""

import logging
from typing import Any, Dict, List, Optional, Tuple
from difflib import SequenceMatcher

from utils.logging_config import setup_logging

# Configure logging
setup_logging()
logger = logging.getLogger(__name__)


class EnhancedValidator:
    """Enhanced validator with data type checking and detailed error reporting."""

    @staticmethod
    def validate_document(
        upload_category: str, document: Dict[str, Any]
    ) -> Tuple[bool, List[str]]:
        """
        Enhanced validation with data type checking and detailed errors.

        Args:
            upload_category: Upload category
            document: Document to validate

        Returns:
            (is_valid, list_of_errors)
        """
        from config.mongodb_schemas import validate_document as basic_validate

        errors = []

        # Basic validation first
        is_valid, error_msg = basic_validate(upload_category, document)
        if not is_valid:
            errors.append(error_msg)

        # Enhanced type checking
        type_errors = EnhancedValidator._validate_types(document)
        errors.extend(type_errors)

        # Validate metadata structure
        metadata_errors = EnhancedValidator._validate_metadata(document)
        errors.extend(metadata_errors)

        # Content-specific validation
        content_errors = EnhancedValidator._validate_content_fields(
            upload_category, document
        )
        errors.extend(content_errors)

        return len(errors) == 0, errors

    @staticmethod
    def _validate_types(document: Dict[str, Any]) -> List[str]:
        """Validate data types of fields."""
        errors = []

        # Check string fields
        string_fields = [
            "source_file",
            "upload_category",
            "primary_type",
            "secondary_type",
            "content_category",
        ]
        for field in string_fields:
            if field in document and not isinstance(document[field], str):
                errors.append(
                    f"Field '{field}' must be a string, got {type(document[field]).__name__}"
                )

        # Check metadata is dict
        if "metadata" in document and not isinstance(document["metadata"], dict):
            errors.append("Field 'metadata' must be a dictionary")

        # Check optional list fields (list of strings)
        list_fields = [
            "child_codes",
            "related_codes",
            "code_hierarchy",
            "snomed_synonyms",
            "snomed_hierarchy",
            "brand_names",
            "modifier_codes",
            "adverse_effects",
            "key_findings",
            "key_topics",
            "control_measures",
            "data_sources",
            "limitations",
            "secondary_outcomes",
            "locations",
            "recommendations_given",
            "questions_asked",
            "answers_provided",
            "patient_concerns",
            "provider_recommendations",
            "informed_consent_topics",
            "symptoms",
            "diagnosis_discussed",
            "medications_discussed",
            "contraindications",
            "warnings",
            "precautions",
            "administration_route",
            "ndc",
            "authors",
        ]
        for field in list_fields:
            if field in document and not isinstance(document[field], (list, type(None))):
                errors.append(
                    f"Field '{field}' must be a list or None, got {type(document[field]).__name__}"
                )

        list_of_dict_fields = [
            "diagnoses",
            "procedures",
            "medications",
            "drug_interactions",
            "chapters",
            "recommendations",
            "care_pathway_steps",
            "conversation",
            "participants",
            "conversation_segments",
            "conversation_actions",
            "problem_list",
            "medication_orders",
            "allergy_details",
            "outcomes",
            "arms",
            "outcome_measures",
            "time_series",
            "section_summaries",
        ]
        for field in list_of_dict_fields:
            if field in document and document[field] is not None:
                if not isinstance(document[field], list):
                    errors.append(
                        f"Field '{field}' must be a list of objects or None, got {type(document[field]).__name__}"
                    )
                    continue
                for entry in document[field]:
                    if entry is not None and not isinstance(entry, dict):
                        errors.append(
                            f"Field '{field}' must contain objects, got {type(entry).__name__}"
                        )
                        break

        # Check optional float fields
        float_fields = ["extraction_confidence", "incidence_rate", "prevalence_rate"]
        for field in float_fields:
            if field in document:
                value = document[field]
                if value is not None and not isinstance(value, (float, int)):
                    errors.append(
                        f"Field '{field}' must be a number, got {type(value).__name__}"
                    )

        return errors

    @staticmethod
    def _validate_metadata(document: Dict[str, Any]) -> List[str]:
        """Validate metadata structure."""
        errors = []

        if "metadata" not in document:
            return errors

        metadata = document["metadata"]

        # Check extraction_confidence range
        if "extraction_confidence" in metadata:
            conf = metadata["extraction_confidence"]
            if conf is not None and (conf < 0.0 or conf > 1.0):
                errors.append(
                    "metadata.extraction_confidence must be between 0.0 and 1.0"
                )

        # Check date fields are strings (ISO format)
        date_fields = ["uploaded_at", "processed_at"]
        for field in date_fields:
            if field in metadata and not isinstance(metadata[field], str):
                errors.append(f"metadata.{field} must be a string (ISO format)")

        return errors

    @staticmethod
    def _validate_content_fields(
        upload_category: str, document: Dict[str, Any]
    ) -> List[str]:
        """Validate content-specific fields based on content_category."""
        errors = []
        content_category = document.get("content_category")

        if not content_category:
            return errors

        # Medical dictionaries - codes
        if content_category == "codes":
            if "code" in document and document["code"]:
                code = document["code"]
                if not isinstance(code, str) or len(code.strip()) == 0:
                    errors.append("Field 'code' must be a non-empty string")
            else:
                errors.append("Field 'code' is required for content_category 'codes'")

        if content_category == "terminology":
            term = document.get("term")
            if not term or not isinstance(term, str):
                errors.append("Field 'term' is required for content_category 'terminology'")

        # Clinical data - test_results
        if content_category == "test_results":
            if "test_name" in document and document["test_name"]:
                if not isinstance(document["test_name"], str):
                    errors.append("Field 'test_name' must be a string")
            else:
                errors.append("Field 'test_name' is required for content_category 'test_results'")

            if not any(
                document.get(field) is not None
                for field in ["test_value", "numeric_value", "text_value"]
            ):
                errors.append(
                    "At least one of 'test_value', 'numeric_value', or 'text_value' is required for test_results"
                )

        if content_category == "reports":
            if not any(
                document.get(field)
                for field in ["report_text", "findings", "impression"]
            ):
                errors.append(
                    "At least one of 'report_text', 'findings', or 'impression' is required for reports"
                )

        if content_category == "clinical_notes":
            if not any(
                document.get(field)
                for field in [
                    "note_text",
                    "history_of_present_illness",
                    "assessment",
                    "plan",
                ]
            ):
                errors.append(
                    "Clinical notes require 'note_text' or key sections like HPI/assessment/plan"
                )

        # Reference data - drug_information
        if content_category == "drug_information":
            if "drug_name" in document and document["drug_name"]:
                if not isinstance(document["drug_name"], str):
                    errors.append("Field 'drug_name' must be a string")
            else:
                errors.append("Field 'drug_name' is required for content_category 'drug_information'")

        if content_category == "guidelines_protocols":
            if not (document.get("protocol_name") or document.get("title")):
                errors.append(
                    "Guidelines require 'protocol_name' or 'title' to be set"
                )

        if content_category == "educational_materials":
            if not (document.get("title") or document.get("subject")):
                errors.append(
                    "Educational materials require 'title' or 'subject' to be set"
                )

        if content_category == "research_publications":
            if not document.get("title"):
                errors.append("Research publications require 'title'")
            authors = document.get("authors")
            if authors is not None and isinstance(authors, list):
                if authors and not isinstance(authors[0], dict):
                    errors.append("Field 'authors' must be a list of objects for research_publications")

        if content_category == "clinical_trials":
            if not (document.get("trial_id") or document.get("trial_name")):
                errors.append("Clinical trials require 'trial_id' or 'trial_name'")

        if content_category in ["patient_interactions", "provider_interactions"]:
            conversation = document.get("conversation")
            participants = document.get("participants")
            if not conversation or not isinstance(conversation, list):
                errors.append("Conversations require a non-empty 'conversation' list")
            else:
                for turn in conversation:
                    if not isinstance(turn, dict):
                        errors.append("Conversation turns must be objects")
                        break
                    if not turn.get("speaker") or not turn.get("text"):
                        errors.append("Each conversation turn requires 'speaker' and 'text'")
                        break

            if not participants or not isinstance(participants, list):
                errors.append("Conversations require a non-empty 'participants' list")
            else:
                for participant in participants:
                    if not isinstance(participant, dict):
                        errors.append("Participants must be objects")
                        break
                    if not participant.get("role"):
                        errors.append("Participants require a 'role'")
                        break

        if content_category in ["surveillance", "public_health_reports", "statistics"]:
            if not document.get("disease"):
                errors.append("Epidemiology items require 'disease'")

        return errors


class DeduplicationChecker:
    """Check for duplicate documents using various matching strategies."""

    @staticmethod
    def find_duplicates(
        mongodb_storage,
        upload_category: str,
        new_document: Dict[str, Any],
        similarity_threshold: float = 0.85,
    ) -> List[Dict[str, Any]]:
        """
        Find potential duplicate documents.

        Args:
            mongodb_storage: MongoDBStorage instance
            upload_category: Upload category
            new_document: New document to check
            similarity_threshold: Similarity threshold (0.0-1.0)

        Returns:
            List of potential duplicate documents with similarity scores
        """
        duplicates = []

        try:
            # Get key fields for matching based on content category
            key_fields = DeduplicationChecker._get_key_fields(
                new_document.get("content_category")
            )

            # Build query based on exact matches on key fields
            query = {}
            for field in key_fields:
                if field in new_document and new_document[field]:
                    query[field] = new_document[field]

            # If we have key fields, search for exact matches first
            if query:
                existing_docs = mongodb_storage.find_documents(
                    upload_category=upload_category, query=query, limit=100
                )

                for doc in existing_docs:
                    similarity = DeduplicationChecker._calculate_similarity(
                        new_document, doc
                    )
                    if similarity >= similarity_threshold:
                        duplicates.append(
                            {
                                "document": doc,
                                "similarity": similarity,
                                "match_type": "exact" if similarity == 1.0 else "fuzzy",
                            }
                        )
            else:
                # Fallback: fuzzy search on text fields
                text_fields = DeduplicationChecker._get_text_fields(
                    new_document.get("content_category")
                )
                for field in text_fields:
                    if field in new_document and new_document[field]:
                        # Simple text search (could be enhanced with full-text search)
                        search_value = str(new_document[field])[:50]  # Limit length
                        existing_docs = mongodb_storage.find_documents(
                            upload_category=upload_category,
                            query={field: {"$regex": search_value, "$options": "i"}},
                            limit=50,
                        )

                        for doc in existing_docs:
                            similarity = DeduplicationChecker._calculate_similarity(
                                new_document, doc
                            )
                            if similarity >= similarity_threshold:
                                duplicates.append(
                                    {
                                        "document": doc,
                                        "similarity": similarity,
                                        "match_type": "fuzzy",
                                    }
                                )
                                break  # Only check first match per field

        except Exception as e:
            logger.warning(f"Error checking for duplicates: {e}")

        # Sort by similarity (highest first)
        duplicates.sort(key=lambda x: x["similarity"], reverse=True)
        return duplicates

    @staticmethod
    def _get_key_fields(content_category: Optional[str]) -> List[str]:
        """Get key fields for duplicate detection based on content category."""
        field_map = {
            "codes": ["code", "code_system_id"],
            "terminology": ["term"],
            "test_results": ["test_name", "test_code", "patient_id"],
            "reports": ["report_title", "report_type"],
            "clinical_notes": ["note_type", "chief_complaint"],
            "drug_information": ["drug_name", "generic_name"],
            "research_publications": ["title", "doi", "pmid"],
            "clinical_trials": ["trial_id", "trial_name"],
            "surveillance": ["disease", "location", "date"],
            "statistics": ["disease", "location", "date"],
        }

        if content_category and content_category in field_map:
            return field_map[content_category]

        # Default key fields
        return ["code", "term", "test_name", "drug_name", "title"]

    @staticmethod
    def _get_text_fields(content_category: Optional[str]) -> List[str]:
        """Get text fields for fuzzy matching."""
        return [
            "description",
            "term",
            "test_name",
            "report_title",
            "drug_name",
            "title",
            "note_text",
        ]

    @staticmethod
    def _calculate_similarity(
        doc1: Dict[str, Any], doc2: Dict[str, Any]
    ) -> float:
        """
        Calculate similarity score between two documents (0.0-1.0).

        Uses multiple strategies:
        1. Exact match on key fields
        2. Fuzzy string matching on text fields
        """
        scores = []

        # Compare key fields
        key_fields = ["code", "term", "test_name", "drug_name", "title", "trial_id"]
        for field in key_fields:
            val1 = doc1.get(field)
            val2 = doc2.get(field)
            if val1 and val2:
                if val1 == val2:
                    scores.append(1.0)
                else:
                    # Fuzzy string match
                    similarity = SequenceMatcher(None, str(val1), str(val2)).ratio()
                    scores.append(similarity)

        # Compare text fields
        text_fields = ["description", "note_text", "abstract"]
        for field in text_fields:
            val1 = doc1.get(field)
            val2 = doc2.get(field)
            if val1 and val2:
                similarity = SequenceMatcher(None, str(val1), str(val2)).ratio()
                scores.append(similarity * 0.5)  # Lower weight for text fields

        if not scores:
            return 0.0

        # Return average similarity
        return sum(scores) / len(scores)


class ReviewWorkflow:
    """Manage review workflow for documents."""

    @staticmethod
    def add_review_fields(document: Dict[str, Any]) -> Dict[str, Any]:
        """Add review workflow fields to a document."""
        if "review" not in document:
            document["review"] = {
                "status": "pending",  # pending, in_review, approved, rejected
                "reviewed_at": None,
                "reviewed_by": None,
                "comments": [],
                "history": [],
            }
        return document

    @staticmethod
    def mark_reviewed(
        document: Dict[str, Any],
        status: str,
        reviewed_by: Optional[str] = None,
        comment: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Mark a document as reviewed.

        Args:
            document: Document to update
            status: Review status (approved, rejected, in_review)
            reviewed_by: User who reviewed
            comment: Optional comment

        Returns:
            Updated document
        """
        from datetime import datetime

        ReviewWorkflow.add_review_fields(document)

        review = document["review"]
        old_status = review.get("status")

        # Update status
        review["status"] = status
        review["reviewed_at"] = datetime.now().isoformat()
        if reviewed_by:
            review["reviewed_by"] = reviewed_by

        # Add comment if provided
        if comment:
            review["comments"].append(
                {
                    "comment": comment,
                    "added_at": datetime.now().isoformat(),
                    "added_by": reviewed_by,
                }
            )

        # Add to history
        review["history"].append(
            {
                "status": status,
                "changed_at": datetime.now().isoformat(),
                "changed_by": reviewed_by,
                "comment": comment,
                "previous_status": old_status,
            }
        )

        return document

    @staticmethod
    def add_comment(
        document: Dict[str, Any], comment: str, added_by: Optional[str] = None
    ) -> Dict[str, Any]:
        """Add a comment to a document."""
        from datetime import datetime

        ReviewWorkflow.add_review_fields(document)

        document["review"]["comments"].append(
            {
                "comment": comment,
                "added_at": datetime.now().isoformat(),
                "added_by": added_by,
            }
        )

        return document

    @staticmethod
    def get_review_status(document: Dict[str, Any]) -> str:
        """Get current review status."""
        return document.get("review", {}).get("status", "pending")

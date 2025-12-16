#!/usr/bin/env python3
"""
MongoDB collection repair script.

Identifies and repairs documents that don't match the expected schema.
"""

import argparse
import logging
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from pymongo.errors import OperationFailure

# Add project root to path for imports
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from utils.mongodb_storage import MongoDBStorage
from utils.mongodb_schema_validator import get_all_collection_schemas
from config.mongodb_schemas import validate_document, SCHEMA_MAP
from utils.logging_config import setup_logging

# Configure logging
setup_logging()
logger = logging.getLogger(__name__)


def check_document(
    document: Dict[str, Any],
    upload_category: str,
) -> Tuple[bool, List[str]]:
    """
    Check if a document matches the expected schema.
    
    Args:
        document: Document to check
        upload_category: Upload category for validation
        
    Returns:
        (is_valid, list_of_issues)
    """
    issues = []
    
    # Use schema validation function
    is_valid, error_message = validate_document(upload_category, document)
    
    if not is_valid:
        issues.append(error_message)
    
    # Additional checks
    required_fields = ["source_file", "upload_category", "primary_type", "secondary_type", "content_category", "metadata"]
    for field in required_fields:
        if field not in document:
            issues.append(f"Missing required field: {field}")
    
    # Check metadata structure
    if "metadata" in document:
        if not isinstance(document["metadata"], dict):
            issues.append("metadata must be a dictionary")
        else:
            metadata_required = ["uploaded_at", "processed_at", "original_filename", "extraction_confidence"]
            for meta_field in metadata_required:
                if meta_field not in document["metadata"]:
                    issues.append(f"Missing required metadata field: {meta_field}")
    
    # Check enum values
    valid_primary_types = ["structured", "unstructured_text", "semi_structured"]
    if "primary_type" in document:
        if document["primary_type"] not in valid_primary_types:
            issues.append(f"Invalid primary_type: {document['primary_type']}. Must be one of {valid_primary_types}")
    
    # Check secondary_type matches upload_category
    if "secondary_type" in document and "upload_category" in document:
        expected_secondary = upload_category.replace("-", "_")
        if document["secondary_type"] != expected_secondary:
            issues.append(
                f"secondary_type '{document['secondary_type']}' does not match upload_category '{upload_category}'"
            )
    
    return len(issues) == 0, issues


def repair_document(
    document: Dict[str, Any],
    upload_category: str,
    issues: List[str],
) -> Dict[str, Any]:
    """
    Repair a document to fix identified issues.
    
    Args:
        document: Document to repair
        upload_category: Upload category
        issues: List of issues found
        
    Returns:
        Repaired document
    """
    repaired = document.copy()
    
    # Fix missing required fields
    if "source_file" not in repaired:
        repaired["source_file"] = "unknown"
    
    if "upload_category" not in repaired:
        repaired["upload_category"] = upload_category
    
    if "primary_type" not in repaired:
        repaired["primary_type"] = "unstructured_text"  # Default
    
    if "secondary_type" not in repaired:
        repaired["secondary_type"] = upload_category.replace("-", "_")
    
    if "content_category" not in repaired:
        repaired["content_category"] = "general"  # Default
    
    # Fix metadata
    if "metadata" not in repaired:
        repaired["metadata"] = {}
    
    if not isinstance(repaired["metadata"], dict):
        repaired["metadata"] = {}
    
    # Ensure required metadata fields
    from datetime import datetime
    if "uploaded_at" not in repaired["metadata"]:
        repaired["metadata"]["uploaded_at"] = datetime.now().isoformat()
    
    if "processed_at" not in repaired["metadata"]:
        repaired["metadata"]["processed_at"] = datetime.now().isoformat()
    
    if "original_filename" not in repaired["metadata"]:
        repaired["metadata"]["original_filename"] = repaired.get("source_file", "unknown").split("/")[-1]
    
    if "extraction_confidence" not in repaired["metadata"]:
        repaired["metadata"]["extraction_confidence"] = 0.0
    
    # Fix invalid enum values
    valid_primary_types = ["structured", "unstructured_text", "semi_structured"]
    if "primary_type" in repaired and repaired["primary_type"] not in valid_primary_types:
        repaired["primary_type"] = "unstructured_text"
    
    # Fix secondary_type mismatch
    if "secondary_type" in repaired:
        expected_secondary = upload_category.replace("-", "_")
        if repaired["secondary_type"] != expected_secondary:
            repaired["secondary_type"] = expected_secondary
    
    return repaired


def check_collection(
    mongo: MongoDBStorage,
    collection_name: str,
    upload_category: str,
    limit: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Check all documents in a collection.
    
    Args:
        mongo: MongoDBStorage instance
        collection_name: Name of the collection
        upload_category: Upload category for validation
        limit: Optional limit on number of documents to check
        
    Returns:
        Dictionary with check results
    """
    collection = mongo.database[collection_name]
    
    total_docs = collection.count_documents({})
    logger.info(f"Checking {total_docs} documents in {collection_name}...")
    
    if limit:
        cursor = collection.find({}).limit(limit)
    else:
        cursor = collection.find({})
    
    valid_count = 0
    invalid_count = 0
    invalid_docs = []
    
    for doc in cursor:
        is_valid, issues = check_document(doc, upload_category)
        
        if is_valid:
            valid_count += 1
        else:
            invalid_count += 1
            invalid_docs.append({
                "_id": str(doc.get("_id")),
                "issues": issues,
                "document": doc,
            })
    
    return {
        "collection_name": collection_name,
        "total_documents": total_docs,
        "valid_documents": valid_count,
        "invalid_documents": invalid_count,
        "invalid_docs": invalid_docs,
    }


def repair_collection(
    mongo: MongoDBStorage,
    collection_name: str,
    upload_category: str,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """
    Repair all invalid documents in a collection.
    
    Args:
        mongo: MongoDBStorage instance
        collection_name: Name of the collection
        upload_category: Upload category for validation
        dry_run: If True, only show what would be repaired
        
    Returns:
        Dictionary with repair results
    """
    collection = mongo.database[collection_name]
    
    # First check for issues
    check_result = check_collection(mongo, collection_name, upload_category)
    
    if check_result["invalid_documents"] == 0:
        logger.info(f"No issues found in {collection_name}")
        return check_result
    
    logger.info(f"Found {check_result['invalid_documents']} invalid documents")
    
    if dry_run:
        logger.info("[DRY RUN] Would repair the following documents:")
        for invalid_doc in check_result["invalid_docs"][:10]:  # Show first 10
            logger.info(f"  Document {invalid_doc['_id']}: {invalid_doc['issues']}")
        return check_result
    
    # Repair documents
    repaired_count = 0
    failed_count = 0
    
    for invalid_doc in check_result["invalid_docs"]:
        try:
            doc = invalid_doc["document"]
            repaired = repair_document(doc, upload_category, invalid_doc["issues"])
            
            # Update document
            collection.replace_one(
                {"_id": doc["_id"]},
                repaired,
            )
            repaired_count += 1
            
        except Exception as e:
            logger.error(f"Failed to repair document {invalid_doc['_id']}: {e}")
            failed_count += 1
    
    logger.info(f"Repaired {repaired_count} documents")
    if failed_count > 0:
        logger.warning(f"Failed to repair {failed_count} documents")
    
    return {
        "collection_name": collection_name,
        "repaired_documents": repaired_count,
        "failed_repairs": failed_count,
    }


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Repair MongoDB collections"
    )
    parser.add_argument(
        "--collection",
        help="Specific collection to repair",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Only check for issues, don't repair",
    )
    parser.add_argument(
        "--repair",
        action="store_true",
        help="Repair issues found",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be repaired without making changes",
    )
    parser.add_argument(
        "--limit",
        type=int,
        help="Limit number of documents to check",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging",
    )
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    if not args.check and not args.repair:
        parser.error("Must specify --check or --repair")
    
    # Collection mapping
    collection_map = {
        "medical_dictionaries": "medical-dictionaries",
        "clinical_data": "clinical-data",
        "reference_data": "reference-data",
        "medical_conversations": "medical-conversations",
        "epidemiology_data": "epidemiology-data",
    }
    
    try:
        # Initialize MongoDB connection
        logger.info("Connecting to MongoDB...")
        mongo = MongoDBStorage()
        logger.info(f"Connected to database: {mongo.database_name}")
        
        if args.collection:
            collections = {args.collection: collection_map.get(args.collection, args.collection)}
        else:
            collections = collection_map
        
        results = []
        
        for collection_name, upload_category in collections.items():
            # Get upload category from collection name if needed
            if collection_name in collection_map:
                upload_category = collection_map[collection_name]
            else:
                # Try to infer from collection name
                upload_category = collection_name.replace("_", "-")
            
            logger.info(f"\n{'='*60}")
            logger.info(f"Processing collection: {collection_name}")
            logger.info(f"{'='*60}")
            
            if args.check:
                result = check_collection(mongo, collection_name, upload_category, args.limit)
                results.append(result)
                
                logger.info(f"Valid documents: {result['valid_documents']}")
                logger.info(f"Invalid documents: {result['invalid_documents']}")
                
                if result["invalid_documents"] > 0:
                    logger.warning("Issues found:")
                    for invalid_doc in result["invalid_docs"][:5]:  # Show first 5
                        logger.warning(f"  Document {invalid_doc['_id']}: {invalid_doc['issues']}")
            
            if args.repair:
                result = repair_collection(
                    mongo,
                    collection_name,
                    upload_category,
                    dry_run=args.dry_run,
                )
                results.append(result)
        
        # Print summary
        logger.info("\n" + "="*60)
        logger.info("Summary")
        logger.info("="*60)
        for result in results:
            if "invalid_documents" in result:
                logger.info(
                    f"{result['collection_name']}: "
                    f"{result['valid_documents']} valid, "
                    f"{result['invalid_documents']} invalid"
                )
            elif "repaired_documents" in result:
                logger.info(
                    f"{result['collection_name']}: "
                    f"{result['repaired_documents']} repaired, "
                    f"{result['failed_repairs']} failed"
                )
        
        mongo.close()
        
    except Exception as e:
        logger.error(f"Failed to repair collections: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()


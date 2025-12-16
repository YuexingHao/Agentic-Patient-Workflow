#!/usr/bin/env python3
"""
MongoDB collection verification script.

Verifies that collections exist, have correct schema validation, and match expected schemas.
"""

import argparse
import logging
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional

from pymongo.errors import OperationFailure

# Add project root to path for imports
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from utils.mongodb_storage import MongoDBStorage
from utils.mongodb_schema_validator import get_all_collection_schemas
from utils.logging_config import setup_logging

# Configure logging
setup_logging()
logger = logging.getLogger(__name__)


# Expected collection names
EXPECTED_COLLECTIONS = [
    "medical_dictionaries",
    "clinical_data",
    "reference_data",
    "medical_conversations",
    "epidemiology_data",
]


def verify_collection_exists(mongo: MongoDBStorage, collection_name: str) -> bool:
    """
    Verify that a collection exists.
    
    Args:
        mongo: MongoDBStorage instance
        collection_name: Name of the collection
        
    Returns:
        True if collection exists
    """
    existing_collections = mongo.database.list_collection_names()
    return collection_name in existing_collections


def get_collection_validator(mongo: MongoDBStorage, collection_name: str) -> Optional[Dict]:
    """
    Get the validator (schema) for a collection.
    
    Args:
        mongo: MongoDBStorage instance
        collection_name: Name of the collection
        
    Returns:
        Validator dictionary or None if not set
    """
    try:
        options = mongo.database.command("listCollections", filter={"name": collection_name})
        for coll_info in options.get("cursor", {}).get("firstBatch", []):
            return coll_info.get("options", {}).get("validator")
    except Exception as e:
        logger.warning(f"Could not get validator for {collection_name}: {e}")
    
    return None


def get_collection_indexes(mongo: MongoDBStorage, collection_name: str) -> List[Dict]:
    """
    Get indexes for a collection.
    
    Args:
        mongo: MongoDBStorage instance
        collection_name: Name of the collection
        
    Returns:
        List of index definitions
    """
    try:
        collection = mongo.database[collection_name]
        indexes = list(collection.list_indexes())
        return indexes
    except Exception as e:
        logger.warning(f"Could not get indexes for {collection_name}: {e}")
        return []


def verify_collection_indexes(mongo: MongoDBStorage, collection_name: str) -> Dict:
    """
    Verify that required indexes exist.
    
    Args:
        mongo: MongoDBStorage instance
        collection_name: Name of the collection
        
    Returns:
        Dictionary with verification results
    """
    required_indexes = [
        "source_file",
        "upload_category",
        "primary_type",
        "secondary_type",
        "content_category",
        "metadata.processed_at",
    ]
    
    existing_indexes = get_collection_indexes(mongo, collection_name)
    existing_index_names = []
    
    for idx in existing_indexes:
        idx_name = idx.get("name", "")
        existing_index_names.append(idx_name)
        
        # Check for compound index
        key = idx.get("key", {})
        if "upload_category" in key and "content_category" in key:
            required_indexes.append("compound_upload_content")
    
    missing_indexes = []
    for req_idx in required_indexes:
        if req_idx == "compound_upload_content":
            # Check if compound index exists
            has_compound = any(
                "upload_category" in idx.get("key", {}) and "content_category" in idx.get("key", {})
                for idx in existing_indexes
            )
            if not has_compound:
                missing_indexes.append("compound(upload_category, content_category)")
        else:
            # Check if single field index exists
            has_index = any(
                req_idx in idx.get("key", {}) or idx.get("name") == req_idx
                for idx in existing_indexes
            )
            if not has_index:
                missing_indexes.append(req_idx)
    
    return {
        "has_all_indexes": len(missing_indexes) == 0,
        "missing_indexes": missing_indexes,
        "existing_indexes": existing_index_names,
    }


def verify_collection(
    mongo: MongoDBStorage,
    collection_name: str,
    expected_schema: Dict,
) -> Dict:
    """
    Verify a single collection.
    
    Args:
        mongo: MongoDBStorage instance
        collection_name: Name of the collection
        expected_schema: Expected JSON schema
        
    Returns:
        Dictionary with verification results
    """
    result = {
        "collection_name": collection_name,
        "exists": False,
        "has_validator": False,
        "validator_matches": False,
        "indexes_ok": False,
        "issues": [],
    }
    
    # Check if collection exists
    result["exists"] = verify_collection_exists(mongo, collection_name)
    if not result["exists"]:
        result["issues"].append("Collection does not exist")
        return result
    
    # Check validator
    existing_validator = get_collection_validator(mongo, collection_name)
    result["has_validator"] = existing_validator is not None
    
    if not result["has_validator"]:
        result["issues"].append("Collection exists but has no schema validation")
    else:
        # Compare validators (simplified - just check if they're similar)
        # In practice, you might want more sophisticated comparison
        expected_validator = expected_schema.get("$jsonSchema", {})
        if existing_validator:
            # Check if required fields match
            expected_required = set(expected_validator.get("required", []))
            existing_required = set(existing_validator.get("$jsonSchema", {}).get("required", []))
            
            if expected_required == existing_required:
                result["validator_matches"] = True
            else:
                missing = expected_required - existing_required
                extra = existing_required - expected_required
                if missing:
                    result["issues"].append(f"Missing required fields in validator: {missing}")
                if extra:
                    result["issues"].append(f"Extra required fields in validator: {extra}")
    
    # Check indexes
    index_result = verify_collection_indexes(mongo, collection_name)
    result["indexes_ok"] = index_result["has_all_indexes"]
    if not result["indexes_ok"]:
        result["issues"].append(f"Missing indexes: {index_result['missing_indexes']}")
    
    return result


def verify_all_collections(
    mongo: MongoDBStorage,
    collections: Optional[List[str]] = None,
    fix: bool = False,
) -> Dict:
    """
    Verify all or specified collections.
    
    Args:
        mongo: MongoDBStorage instance
        collections: List of collection names to verify (None = all)
        fix: If True, attempt to fix issues
        
    Returns:
        Dictionary with verification results
    """
    all_schemas = get_all_collection_schemas()
    
    if collections:
        schemas = {name: all_schemas[name] for name in collections if name in all_schemas}
    else:
        schemas = all_schemas
    
    results = {
        "verified": [],
        "issues": [],
        "missing": [],
    }
    
    for collection_name, expected_schema in schemas.items():
        logger.info(f"\n{'='*60}")
        logger.info(f"Verifying collection: {collection_name}")
        logger.info(f"{'='*60}")
        
        result = verify_collection(mongo, collection_name, expected_schema)
        
        if not result["exists"]:
            results["missing"].append(collection_name)
            logger.warning(f"Collection {collection_name} does not exist")
        elif result["issues"]:
            results["issues"].append(result)
            logger.warning(f"Issues found in {collection_name}:")
            for issue in result["issues"]:
                logger.warning(f"  - {issue}")
            
            if fix:
                logger.info(f"Attempting to fix {collection_name}...")
                # Import setup function to fix
                from scripts.mongodb_setup import setup_collection
                setup_collection(mongo, collection_name, expected_schema, dry_run=False)
        else:
            results["verified"].append(collection_name)
            logger.info(f"✓ {collection_name} is valid")
    
    return results


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Verify MongoDB collections match expected schemas"
    )
    parser.add_argument(
        "--collection",
        action="append",
        help="Specific collection(s) to verify (can be used multiple times)",
    )
    parser.add_argument(
        "--fix",
        action="store_true",
        help="Attempt to fix issues found",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging",
    )
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        # Initialize MongoDB connection
        logger.info("Connecting to MongoDB...")
        mongo = MongoDBStorage()
        logger.info(f"Connected to database: {mongo.database_name}")
        
        # Verify collections
        results = verify_all_collections(
            mongo,
            collections=args.collection,
            fix=args.fix,
        )
        
        # Print summary
        logger.info("\n" + "="*60)
        logger.info("Verification Summary")
        logger.info("="*60)
        logger.info(f"Valid collections: {len(results['verified'])}")
        for name in results["verified"]:
            logger.info(f"  ✓ {name}")
        
        if results["missing"]:
            logger.warning(f"Missing collections: {len(results['missing'])}")
            for name in results["missing"]:
                logger.warning(f"  ✗ {name} (does not exist)")
        
        if results["issues"]:
            logger.warning(f"Collections with issues: {len(results['issues'])}")
            for result in results["issues"]:
                logger.warning(f"  ✗ {result['collection_name']}")
                for issue in result["issues"]:
                    logger.warning(f"    - {issue}")
            sys.exit(1)
        else:
            logger.info("All collections are valid!")
        
        mongo.close()
        
    except Exception as e:
        logger.error(f"Failed to verify collections: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()


#!/usr/bin/env python3
"""
MongoDB collection setup script.

Creates all required collections with JSON Schema validation and indexes.
"""

import argparse
import logging
import os
import sys
from pathlib import Path
from typing import List, Optional

from pymongo.errors import CollectionInvalid, OperationFailure

# Add project root to path for imports
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from utils.mongodb_storage import MongoDBStorage
from utils.mongodb_schema_validator import get_all_collection_schemas
from utils.logging_config import setup_logging

# Configure logging
setup_logging()
logger = logging.getLogger(__name__)


# Collection mapping: upload category -> collection name
COLLECTION_MAP = {
    "medical-dictionaries": "medical_dictionaries",
    "clinical-data": "clinical_data",
    "reference-data": "reference_data",
    "medical-conversations": "medical_conversations",
    "epidemiology-data": "epidemiology_data",
}


def create_indexes(collection, collection_name: str) -> None:
    """
    Create indexes for a collection.
    
    Args:
        collection: MongoDB collection object
        collection_name: Name of the collection
    """
    indexes = [
        ("source_file", {}),
        ("upload_category", {}),
        ("primary_type", {}),
        ("secondary_type", {}),
        ("content_category", {}),
        ("metadata.processed_at", {}),
        (("upload_category", "content_category"), {}),  # Compound index
    ]
    
    for index_spec, options in indexes:
        try:
            if isinstance(index_spec, tuple):
                # Compound index
                index_list = [(field, 1) for field in index_spec]
                collection.create_index(index_list, **options)
                logger.info(f"Created compound index on {index_spec} for {collection_name}")
            else:
                # Single field index
                collection.create_index(index_spec, **options)
                logger.info(f"Created index on {index_spec} for {collection_name}")
        except OperationFailure as e:
            logger.warning(f"Failed to create index on {index_spec} for {collection_name}: {e}")


def setup_collection(
    mongo: MongoDBStorage,
    collection_name: str,
    json_schema: dict,
    dry_run: bool = False,
) -> bool:
    """
    Setup a single collection with schema validation.
    
    Args:
        mongo: MongoDBStorage instance
        collection_name: Name of the collection
        json_schema: MongoDB JSON Schema for validation
        dry_run: If True, only show what would be done
        
    Returns:
        True if successful, False otherwise
    """
    try:
        collection = mongo.database[collection_name]
        
        # Check if collection exists
        existing_collections = mongo.database.list_collection_names()
        collection_exists = collection_name in existing_collections
        
        if collection_exists:
            logger.info(f"Collection {collection_name} already exists")
            
            # Check if validator is set
            try:
                options = mongo.database.command("listCollections", filter={"name": collection_name})
                for coll_info in options.get("cursor", {}).get("firstBatch", []):
                    existing_validator = coll_info.get("options", {}).get("validator")
                    
                    if existing_validator:
                        logger.info(f"Collection {collection_name} already has schema validation")
                        if not dry_run:
                            # Update validator if different
                            if existing_validator != json_schema:
                                logger.info(f"Updating schema validation for {collection_name}")
                                mongo.database.command(
                                    "collMod",
                                    collection_name,
                                    validator=json_schema,
                                )
                    else:
                        logger.info(f"Collection {collection_name} exists but has no schema validation")
                        if not dry_run:
                            logger.info(f"Adding schema validation to {collection_name}")
                            mongo.database.command(
                                "collMod",
                                collection_name,
                                validator=json_schema,
                            )
            except Exception as e:
                logger.warning(f"Could not check existing validator for {collection_name}: {e}")
        else:
            if dry_run:
                logger.info(f"[DRY RUN] Would create collection {collection_name} with schema validation")
            else:
                logger.info(f"Creating collection {collection_name} with schema validation")
                mongo.database.create_collection(
                    collection_name,
                    validator=json_schema,
                )
                logger.info(f"Successfully created collection {collection_name}")
        
        # Create indexes
        if not dry_run:
            create_indexes(collection, collection_name)
        else:
            logger.info(f"[DRY RUN] Would create indexes for {collection_name}")
        
        return True
        
    except CollectionInvalid as e:
        logger.error(f"Collection {collection_name} is invalid: {e}")
        return False
    except OperationFailure as e:
        logger.error(f"Operation failed for {collection_name}: {e}")
        return False
    except Exception as e:
        logger.error(f"Unexpected error setting up {collection_name}: {e}")
        return False


def setup_all_collections(
    mongo: MongoDBStorage,
    collections: Optional[List[str]] = None,
    dry_run: bool = False,
) -> dict:
    """
    Setup all or specified collections.
    
    Args:
        mongo: MongoDBStorage instance
        collections: List of collection names to setup (None = all)
        dry_run: If True, only show what would be done
        
    Returns:
        Dictionary with setup results
    """
    all_schemas = get_all_collection_schemas()
    
    if collections:
        # Filter to requested collections
        schemas = {name: all_schemas[name] for name in collections if name in all_schemas}
        if len(schemas) != len(collections):
            missing = set(collections) - set(schemas.keys())
            logger.warning(f"Unknown collections: {missing}")
    else:
        schemas = all_schemas
    
    results = {
        "success": [],
        "failed": [],
    }
    
    for collection_name, json_schema in schemas.items():
        logger.info(f"\n{'='*60}")
        logger.info(f"Setting up collection: {collection_name}")
        logger.info(f"{'='*60}")
        
        success = setup_collection(mongo, collection_name, json_schema, dry_run)
        
        if success:
            results["success"].append(collection_name)
        else:
            results["failed"].append(collection_name)
    
    return results


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Setup MongoDB collections with schema validation"
    )
    parser.add_argument(
        "--collection",
        action="append",
        help="Specific collection(s) to setup (can be used multiple times)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be done without making changes",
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
        
        # Setup collections
        results = setup_all_collections(
            mongo,
            collections=args.collection,
            dry_run=args.dry_run,
        )
        
        # Print summary
        logger.info("\n" + "="*60)
        logger.info("Setup Summary")
        logger.info("="*60)
        logger.info(f"Successfully setup: {len(results['success'])} collection(s)")
        for name in results["success"]:
            logger.info(f"  ✓ {name}")
        
        if results["failed"]:
            logger.warning(f"Failed to setup: {len(results['failed'])} collection(s)")
            for name in results["failed"]:
                logger.warning(f"  ✗ {name}")
            sys.exit(1)
        else:
            logger.info("All collections setup successfully!")
            if args.dry_run:
                logger.info("(This was a dry run - no changes were made)")
        
        mongo.close()
        
    except Exception as e:
        logger.error(f"Failed to setup collections: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()


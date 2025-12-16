#!/usr/bin/env python3
"""
MongoDB database management utility.

Provides commands for managing MongoDB database: stats, backup, restore, clean, index management.
"""

import argparse
import json
import logging
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from pymongo.errors import OperationFailure

# Add project root to path for imports
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from utils.mongodb_storage import MongoDBStorage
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


def cmd_stats(mongo: MongoDBStorage, collection: Optional[str] = None) -> None:
    """
    Display database statistics.
    
    Args:
        mongo: MongoDBStorage instance
        collection: Optional collection name to get stats for
    """
    if collection:
        collections = [collection]
    else:
        collections = mongo.database.list_collection_names()
    
    logger.info("\n" + "="*60)
    logger.info("Database Statistics")
    logger.info("="*60)
    
    total_docs = 0
    total_size = 0
    
    for coll_name in collections:
        try:
            coll = mongo.database[coll_name]
            count = coll.count_documents({})
            stats = mongo.database.command("collStats", coll_name)
            size = stats.get("size", 0)
            storage_size = stats.get("storageSize", 0)
            
            total_docs += count
            total_size += size
            
            logger.info(f"\nCollection: {coll_name}")
            logger.info(f"  Documents: {count:,}")
            logger.info(f"  Size: {size:,} bytes ({size / 1024 / 1024:.2f} MB)")
            logger.info(f"  Storage Size: {storage_size:,} bytes ({storage_size / 1024 / 1024:.2f} MB)")
            
            # Get indexes
            indexes = list(coll.list_indexes())
            logger.info(f"  Indexes: {len(indexes)}")
            for idx in indexes:
                idx_name = idx.get("name", "unknown")
                idx_keys = list(idx.get("key", {}).keys())
                logger.info(f"    - {idx_name}: {idx_keys}")
            
            # Get sample document
            sample = coll.find_one()
            if sample:
                logger.info(f"  Sample fields: {list(sample.keys())[:10]}...")
        
        except Exception as e:
            logger.error(f"Error getting stats for {coll_name}: {e}")
    
    logger.info(f"\n{'='*60}")
    logger.info(f"Total Documents: {total_docs:,}")
    logger.info(f"Total Size: {total_size:,} bytes ({total_size / 1024 / 1024:.2f} MB)")
    logger.info(f"{'='*60}")


def cmd_backup(
    mongo: MongoDBStorage,
    output: str,
    collection: Optional[str] = None,
    compress: bool = False,
) -> None:
    """
    Backup database or collection to JSON file.
    
    Args:
        mongo: MongoDBStorage instance
        output: Output file path
        collection: Optional collection name to backup
        compress: Whether to compress the backup
    """
    output_path = Path(output)
    
    if collection:
        collections = [collection]
    else:
        collections = mongo.database.list_collection_names()
    
    backup_data = {
        "database": mongo.database_name,
        "backup_date": datetime.now().isoformat(),
        "collections": {},
    }
    
    logger.info(f"Backing up to {output_path}...")
    
    for coll_name in collections:
        logger.info(f"Backing up collection: {coll_name}...")
        coll = mongo.database[coll_name]
        documents = list(coll.find({}))
        backup_data["collections"][coll_name] = documents
        logger.info(f"  Backed up {len(documents)} documents")
    
    # Write backup
    if compress:
        import gzip
        with gzip.open(f"{output_path}.gz", "wt", encoding="utf-8") as f:
            json.dump(backup_data, f, indent=2, default=str)
        logger.info(f"Backup saved to {output_path}.gz (compressed)")
    else:
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(backup_data, f, indent=2, default=str)
        logger.info(f"Backup saved to {output_path}")


def cmd_restore(
    mongo: MongoDBStorage,
    input_file: str,
    collection: Optional[str] = None,
    drop_existing: bool = False,
) -> None:
    """
    Restore database or collection from backup.
    
    Args:
        mongo: MongoDBStorage instance
        input_file: Input backup file path
        collection: Optional collection name to restore
        drop_existing: Whether to drop existing collections before restore
    """
    input_path = Path(input_file)
    
    # Handle compressed backups
    if input_path.suffix == ".gz" or str(input_path).endswith(".gz"):
        import gzip
        with gzip.open(input_path, "rt", encoding="utf-8") as f:
            backup_data = json.load(f)
    else:
        with open(input_path, "r", encoding="utf-8") as f:
            backup_data = json.load(f)
    
    logger.info(f"Restoring from {input_path}...")
    logger.info(f"Backup date: {backup_data.get('backup_date', 'unknown')}")
    
    collections_to_restore = backup_data.get("collections", {})
    
    if collection:
        if collection not in collections_to_restore:
            logger.error(f"Collection {collection} not found in backup")
            return
        collections_to_restore = {collection: collections_to_restore[collection]}
    
    for coll_name, documents in collections_to_restore.items():
        logger.info(f"Restoring collection: {coll_name}...")
        
        coll = mongo.database[coll_name]
        
        if drop_existing:
            logger.warning(f"Dropping existing collection: {coll_name}")
            coll.drop()
        
        if documents:
            coll.insert_many(documents)
            logger.info(f"  Restored {len(documents)} documents")
        else:
            logger.info(f"  Collection is empty")


def cmd_clean(
    mongo: MongoDBStorage,
    collection: Optional[str] = None,
    query: Optional[str] = None,
    drop: bool = False,
    confirm: bool = False,
) -> None:
    """
    Clean collections (remove documents or drop collections).
    
    Args:
        mongo: MongoDBStorage instance
        collection: Optional collection name to clean
        query: MongoDB query string (JSON) to match documents
        drop: If True, drop the collection instead of deleting documents
        confirm: If True, skip confirmation prompt
    """
    if collection:
        collections = [collection]
    else:
        collections = mongo.database.list_collection_names()
    
    if drop and not confirm:
        response = input(
            f"Are you sure you want to DROP {len(collections)} collection(s)? "
            "This cannot be undone! (yes/no): "
        )
        if response.lower() != "yes":
            logger.info("Operation cancelled")
            return
    
    for coll_name in collections:
        try:
            coll = mongo.database[coll_name]
            
            if drop:
                logger.warning(f"Dropping collection: {coll_name}")
                coll.drop()
                logger.info(f"  Dropped {coll_name}")
            else:
                if query:
                    query_dict = json.loads(query)
                    result = coll.delete_many(query_dict)
                    logger.info(f"Deleted {result.deleted_count} documents from {coll_name}")
                else:
                    count = coll.count_documents({})
                    if not confirm:
                        response = input(
                            f"Delete all {count} documents from {coll_name}? (yes/no): "
                        )
                        if response.lower() != "yes":
                            continue
                    result = coll.delete_many({})
                    logger.info(f"Deleted {result.deleted_count} documents from {coll_name}")
        
        except Exception as e:
            logger.error(f"Error cleaning {coll_name}: {e}")


def cmd_index(
    mongo: MongoDBStorage,
    collection: Optional[str] = None,
    action: str = "list",
) -> None:
    """
    Manage indexes.
    
    Args:
        mongo: MongoDBStorage instance
        collection: Optional collection name
        action: Action to perform (list, create, rebuild)
    """
    if collection:
        collections = [collection]
    else:
        collections = mongo.database.list_collection_names()
    
    for coll_name in collections:
        try:
            coll = mongo.database[coll_name]
            
            if action == "list":
                logger.info(f"\nIndexes for {coll_name}:")
                indexes = list(coll.list_indexes())
                for idx in indexes:
                    idx_name = idx.get("name", "unknown")
                    idx_keys = list(idx.get("key", {}).keys())
                    logger.info(f"  - {idx_name}: {idx_keys}")
            
            elif action == "create":
                logger.info(f"Creating indexes for {coll_name}...")
                from scripts.mongodb_setup import create_indexes
                create_indexes(coll, coll_name)
            
            elif action == "rebuild":
                logger.info(f"Rebuilding indexes for {coll_name}...")
                coll.reindex()
                logger.info(f"  Rebuilt indexes for {coll_name}")
        
        except Exception as e:
            logger.error(f"Error managing indexes for {coll_name}: {e}")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="MongoDB database management utility"
    )
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")
    
    # Stats command
    stats_parser = subparsers.add_parser("stats", help="Display database statistics")
    stats_parser.add_argument(
        "--collection",
        help="Specific collection to get stats for",
    )
    
    # Backup command
    backup_parser = subparsers.add_parser("backup", help="Backup database")
    backup_parser.add_argument(
        "--output",
        required=True,
        help="Output file path",
    )
    backup_parser.add_argument(
        "--collection",
        help="Specific collection to backup",
    )
    backup_parser.add_argument(
        "--compress",
        action="store_true",
        help="Compress backup file",
    )
    
    # Restore command
    restore_parser = subparsers.add_parser("restore", help="Restore database")
    restore_parser.add_argument(
        "--input",
        required=True,
        help="Input backup file path",
    )
    restore_parser.add_argument(
        "--collection",
        help="Specific collection to restore",
    )
    restore_parser.add_argument(
        "--drop-existing",
        action="store_true",
        help="Drop existing collections before restore",
    )
    
    # Clean command
    clean_parser = subparsers.add_parser("clean", help="Clean collections")
    clean_parser.add_argument(
        "--collection",
        help="Specific collection to clean",
    )
    clean_parser.add_argument(
        "--query",
        help="MongoDB query (JSON) to match documents to delete",
    )
    clean_parser.add_argument(
        "--drop",
        action="store_true",
        help="Drop collection instead of deleting documents",
    )
    clean_parser.add_argument(
        "--confirm",
        action="store_true",
        help="Skip confirmation prompt",
    )
    
    # Index command
    index_parser = subparsers.add_parser("index", help="Manage indexes")
    index_parser.add_argument(
        "--collection",
        help="Specific collection",
    )
    index_parser.add_argument(
        "--action",
        choices=["list", "create", "rebuild"],
        default="list",
        help="Action to perform",
    )
    
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging",
    )
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    try:
        # Initialize MongoDB connection
        logger.info("Connecting to MongoDB...")
        mongo = MongoDBStorage()
        logger.info(f"Connected to database: {mongo.database_name}")
        
        # Execute command
        if args.command == "stats":
            cmd_stats(mongo, args.collection)
        elif args.command == "backup":
            cmd_backup(mongo, args.output, args.collection, args.compress)
        elif args.command == "restore":
            cmd_restore(mongo, args.input, args.collection, args.drop_existing)
        elif args.command == "clean":
            cmd_clean(mongo, args.collection, args.query, args.drop, args.confirm)
        elif args.command == "index":
            cmd_index(mongo, args.collection, args.action)
        
        mongo.close()
        
    except Exception as e:
        logger.error(f"Command failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()


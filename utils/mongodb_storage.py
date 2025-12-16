#!/usr/bin/env python3
"""
MongoDB storage utility for processed data.

Provides a unified interface for storing and retrieving processed data from MongoDB.
Each upload category has its own collection, and each document represents one extracted data item.
"""

import logging
import os
from datetime import datetime
from typing import Any, Dict, List, Optional

from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.database import Database
from pymongo.errors import ConnectionFailure, OperationFailure
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import after dotenv to ensure env vars are loaded
from utils.logging_config import setup_logging

# Configure logging (centralized)
setup_logging()
logger = logging.getLogger(__name__)


class MongoDBStorage:
    """Utility class for MongoDB storage operations."""

    def __init__(
        self,
        connection_string: Optional[str] = None,
        database_name: Optional[str] = None,
    ):
        """
        Initialize MongoDB storage client.

        Args:
            connection_string: MongoDB connection string (defaults to env var)
            database_name: MongoDB database name (defaults to env var)
        """
        # Get connection details from parameters or environment
        self.connection_string = connection_string or os.getenv(
            "MONGODB_CONNECTION_STRING", "mongodb://localhost:27017"
        )
        self.database_name = database_name or os.getenv(
            "MONGODB_DATABASE_NAME", "novitas_data"
        )

        # Initialize MongoDB client
        try:
            self.client = MongoClient(
                self.connection_string,
                serverSelectionTimeoutMS=5000,  # 5 second timeout
            )
            # Test connection
            self.client.admin.command("ping")
            logger.info(f"Connected to MongoDB: {self.database_name}")
        except ConnectionFailure as e:
            raise ValueError(
                f"Failed to connect to MongoDB: {e}. "
                "Please check your connection string and ensure MongoDB is running."
            )

        # Get database
        self.database: Database = self.client[self.database_name]

        # Collection name mapping: upload category -> collection name
        self.collection_map = {
            "medical-dictionaries": "medical_dictionaries",
            "clinical-data": "clinical_data",
            "reference-data": "reference_data",
            "medical-conversations": "medical_conversations",
            "epidemiology-data": "epidemiology_data",
        }

        # Optionally ensure indexes on common fields for better query performance.
        #
        # Historically this was always executed on initialization, but that causes
        # unnecessary overhead for short-lived scripts and for applications that
        # manage indexes separately (for example via `scripts/mongodb_setup.py`).
        # To keep startup light by default, index creation is now opt‑in and
        # controlled via an environment variable.
        if os.getenv("MONGODB_AUTO_CREATE_INDEXES", "false").lower() == "true":
            self._create_indexes()

    def _create_indexes(self) -> None:
        """Create indexes on common fields for better query performance."""
        for collection_name in self.collection_map.values():
            try:
                collection = self.database[collection_name]
                # Index on source_file for quick lookups
                collection.create_index("source_file")
                # Index on upload_category
                collection.create_index("upload_category")
                # Index on classification fields for filtering
                collection.create_index("primary_type")
                collection.create_index("secondary_type")
                collection.create_index("content_category")
                # Compound index for common queries
                collection.create_index(
                    [("upload_category", 1), ("content_category", 1)]
                )
                # Index on metadata.processed_at for date range queries
                collection.create_index("metadata.processed_at")
                logger.debug(f"Created indexes for collection: {collection_name}")
            except OperationFailure as e:
                logger.warning(f"Failed to create indexes for {collection_name}: {e}")

    def _get_collection_name(self, upload_category: str) -> str:
        """
        Get MongoDB collection name from upload category.

        Args:
            upload_category: Upload category (e.g., "medical-dictionaries")

        Returns:
            Collection name (e.g., "medical_dictionaries")
        """
        collection_name = self.collection_map.get(upload_category)
        if not collection_name:
            raise ValueError(
                f"Unknown upload category: {upload_category}. "
                f"Valid categories: {list(self.collection_map.keys())}"
            )
        return collection_name

    def insert_document(
        self, upload_category: str, document: Dict[str, Any]
    ) -> str:
        """
        Insert a single document into the appropriate collection.

        Args:
            upload_category: Upload category (determines collection)
            document: Document to insert (must include classification fields)

        Returns:
            Inserted document _id as string
        """
        collection_name = self._get_collection_name(upload_category)
        collection: Collection = self.database[collection_name]

        # Ensure document has required fields
        if "upload_category" not in document:
            document["upload_category"] = upload_category
        if "metadata" not in document:
            document["metadata"] = {}
        # Use the nested 'processed_at' field inside metadata; the previous
        # check for a dotted key ('metadata.processed_at') was incorrect and
        # would always evaluate as missing.
        if "processed_at" not in document["metadata"]:
            document["metadata"]["processed_at"] = datetime.now().isoformat()

        try:
            result = collection.insert_one(document)
            logger.debug(
                f"Inserted document into {collection_name}: {result.inserted_id}"
            )
            return str(result.inserted_id)
        except Exception as e:
            logger.error(f"Failed to insert document into {collection_name}: {e}")
            raise

    def insert_documents(
        self, upload_category: str, documents: List[Dict[str, Any]]
    ) -> List[str]:
        """
        Insert multiple documents into the appropriate collection.

        Args:
            upload_category: Upload category (determines collection)
            documents: List of documents to insert

        Returns:
            List of inserted document _ids as strings
        """
        if not documents:
            return []

        collection_name = self._get_collection_name(upload_category)
        collection: Collection = self.database[collection_name]

        # Ensure all documents have required fields
        for doc in documents:
            if "upload_category" not in doc:
                doc["upload_category"] = upload_category
            if "metadata" not in doc:
                doc["metadata"] = {}
            if "processed_at" not in doc["metadata"]:
                doc["metadata"]["processed_at"] = datetime.now().isoformat()

        try:
            result = collection.insert_many(documents)
            logger.info(
                f"Inserted {len(result.inserted_ids)} documents into {collection_name}"
            )
            return [str(id) for id in result.inserted_ids]
        except Exception as e:
            logger.error(f"Failed to insert documents into {collection_name}: {e}")
            raise

    def find_documents(
        self,
        upload_category: str,
        query: Optional[Dict[str, Any]] = None,
        limit: Optional[int] = None,
        skip: Optional[int] = None,
        sort: Optional[List[tuple]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Find documents in the appropriate collection.

        Args:
            upload_category: Upload category (determines collection)
            query: MongoDB query filter (default: find all)
            limit: Maximum number of documents to return
            skip: Number of documents to skip
            sort: List of (field, direction) tuples for sorting

        Returns:
            List of matching documents
        """
        collection_name = self._get_collection_name(upload_category)
        collection: Collection = self.database[collection_name]

        query = query or {}
        cursor = collection.find(query)

        if sort:
            cursor = cursor.sort(sort)

        if skip:
            cursor = cursor.skip(skip)

        if limit:
            cursor = cursor.limit(limit)

        try:
            documents = list(cursor)
            logger.debug(f"Found {len(documents)} documents in {collection_name}")
            return documents
        except Exception as e:
            logger.error(f"Failed to find documents in {collection_name}: {e}")
            raise

    def update_document(
        self,
        upload_category: str,
        query: Dict[str, Any],
        update: Dict[str, Any],
        upsert: bool = False,
    ) -> int:
        """
        Update documents in the appropriate collection.

        Args:
            upload_category: Upload category (determines collection)
            query: MongoDB query filter
            update: MongoDB update operation
            upsert: If True, insert document if it doesn't exist

        Returns:
            Number of documents modified
        """
        collection_name = self._get_collection_name(upload_category)
        collection: Collection = self.database[collection_name]

        try:
            result = collection.update_many(query, update, upsert=upsert)
            logger.debug(
                f"Updated {result.modified_count} documents in {collection_name}"
            )
            return result.modified_count
        except Exception as e:
            logger.error(f"Failed to update documents in {collection_name}: {e}")
            raise

    def delete_document(
        self, upload_category: str, query: Dict[str, Any]
    ) -> int:
        """
        Delete documents from the appropriate collection.

        Args:
            upload_category: Upload category (determines collection)
            query: MongoDB query filter

        Returns:
            Number of documents deleted
        """
        collection_name = self._get_collection_name(upload_category)
        collection: Collection = self.database[collection_name]

        try:
            result = collection.delete_many(query)
            logger.info(
                f"Deleted {result.deleted_count} documents from {collection_name}"
            )
            return result.deleted_count
        except Exception as e:
            logger.error(f"Failed to delete documents from {collection_name}: {e}")
            raise

    def list_collections(self) -> List[str]:
        """
        List all collection names in the database.

        Returns:
            List of collection names
        """
        try:
            collections = self.database.list_collection_names()
            return collections
        except Exception as e:
            logger.error(f"Failed to list collections: {e}")
            raise

    def get_collection_stats(self, upload_category: str) -> Dict[str, Any]:
        """(Deprecated) Placeholder for collection statistics helper.

        This method is no longer used; stats are obtained directly via
        scripts like `scripts/mongodb_manager.py`. It is kept only to
        avoid breaking external callers and may be removed in a future
        major version.
        """
        raise NotImplementedError(
            "MongoDBStorage.get_collection_stats is deprecated; "
            "use scripts/mongodb_manager.py stats instead."
        )

    def close(self) -> None:
        """Close MongoDB connection."""
        if self.client:
            self.client.close()
            logger.info("Closed MongoDB connection")

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()

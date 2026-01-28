#!/usr/bin/env python3
"""
Flask web application for Novitas Data Processing Pipeline.

Provides web interface for:
- Uploading files to S3
- Viewing raw bucket contents
- Processing files with AI extraction
- Reviewing processed data in MongoDB
"""

import json
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Tuple, List

from flask import Flask, request, jsonify, render_template, send_file
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

from config.config_loader import ConfigLoader
from scripts.upload_tool import UploadTool
from utils.logging_config import setup_logging
from utils.s3_storage import S3Storage
from utils.mongodb_storage import MongoDBStorage
from utils.data_quality import ReviewWorkflow
from web.app_helpers import (
    build_search_query,
    find_processed_item,
    flatten_dict,
    get_allowed_categories,
    get_upload_history_collection,
    validate_category,
)
from web.constants import (
    PROCESSING_STATUS_COMPLETE,
    PROCESSING_STATUS_FAILED,
    PROCESSING_STATUS_PENDING,
    PROCESSING_STATUS_PROCESSING,
    REVIEW_STATUSES,
)

# Load environment variables
load_dotenv()

# Configure logging (centralized)
setup_logging()
logger = logging.getLogger(__name__)

# Initialize Flask app
# Configure static and template folders relative to this file
app = Flask(
    __name__,
    template_folder="templates",
    static_folder="static",
    static_url_path="/static"
)

# Base directory and sandbox file
ROOT_DIR = Path(__file__).resolve().parents[1]
SANDBOX_FILE = ROOT_DIR / "sample_clinical_data.json"

# Configure Flask
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024  # 100MB max file size
app.config["UPLOAD_FOLDER"] = "/tmp"  # Temporary directory for file uploads

# Initialize S3 storage
try:
    s3_storage = S3Storage()
    logger.info("S3 storage initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize S3 storage: {e}")
    s3_storage = None

# Initialize config loader
try:
    config_loader = ConfigLoader()
    logger.info("Config loader initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize config loader: {e}")
    config_loader = None

# Initialize MongoDB storage
try:
    mongodb_storage = MongoDBStorage()
    logger.info("MongoDB storage initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize MongoDB storage: {e}")
    mongodb_storage = None


def _get_allowed_categories() -> List[str]:
    return get_allowed_categories(config_loader, logger)


def _validate_category(category: str) -> Tuple[bool, str]:
    return validate_category(category, config_loader, logger)


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({"success": False, "error": "Endpoint not found"}), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    logger.error(f"Internal server error: {error}")
    return jsonify({"success": False, "error": "Internal server error"}), 500


@app.errorhandler(RequestEntityTooLarge)
def handle_file_too_large(error):
    """Handle file too large errors."""
    return (
        jsonify(
            {
                "success": False,
                "error": f"File too large. Maximum size: {app.config['MAX_CONTENT_LENGTH'] / (1024 * 1024)}MB",
            }
        ),
        413,
    )


@app.route("/")
def index():
    """Main page with upload form."""
    categories = _get_allowed_categories()
    return render_template("index.html", categories=categories)


@app.route("/raw-bucket")
def raw_bucket_page():
    """Page displaying raw bucket contents."""
    return render_template("raw_bucket.html")


@app.route("/upload-history")
def upload_history_page():
    """Page displaying upload history."""
    return render_template("upload_history.html")


@app.route("/processed-data")
def processed_data_page():
    """Page displaying processed data review."""
    return render_template("processed_data.html")


@app.route("/api/health", methods=["GET"])
def health_check():
    """Health check endpoint."""
    status = {
        "status": "healthy",
        "s3_configured": s3_storage is not None,
        "mongodb_configured": mongodb_storage is not None,
        "config_loaded": config_loader is not None,
    }
    if s3_storage:
        status["raw_bucket"] = s3_storage.raw_bucket
    return jsonify(status), 200


@app.route("/upload", methods=["POST"])
def upload_file():
    """
    Upload a file to S3 raw bucket.

    Request:
        - file: File to upload (multipart/form-data)
        - category: Dataset category (optional, defaults to first available category from config)

    Returns:
        JSON response with success status and S3 key
        Format: {"success": true/false, "message": "...", "s3_key": "..."}
    """
    if s3_storage is None:
        return (
            jsonify({"success": False, "message": "S3 storage not configured"}),
            500,
        )

    # Check if file is present
    if "file" not in request.files:
        return jsonify({"success": False, "message": "No file provided"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"success": False, "message": "No file selected"}), 400

    # Get category from form or use first available category as default
    category = request.form.get("category", "").strip()
    if not category:
        # Get first available category from config as default
        allowed_categories = _get_allowed_categories()
        if allowed_categories:
            category = allowed_categories[0]
        else:
            return jsonify({"success": False, "message": "No dataset categories configured"}), 400

    # Validate category exists in config
    is_valid, error_msg = _validate_category(category)
    if not is_valid:
        return jsonify({"success": False, "message": error_msg}), 400

    # Secure the filename
    filename = secure_filename(file.filename)
    if not filename:
        return jsonify({"success": False, "message": "Invalid filename"}), 400

    temp_path = None
    try:
        # Save file temporarily
        temp_path = Path(app.config["UPLOAD_FOLDER"]) / filename
        temp_path.parent.mkdir(parents=True, exist_ok=True)
        file.save(str(temp_path))

        # Use UploadTool for proper validation and S3 upload
        # Note: No automatic processing - files are stored in S3 raw bucket only
        upload_tool = UploadTool(category)
        
        # Upload file (this includes validation and S3 upload, but NO classification or processing)
        upload_result = upload_tool.upload_file(temp_path)

        # Record upload history in MongoDB (if configured)
        history_collection = get_upload_history_collection(mongodb_storage)
        if history_collection is not None:
            now = datetime.now().isoformat()
            history_collection.update_one(
                {"s3_key": upload_result["s3_key"]},
                {
                    "$set": {
                        "filename": filename,
                        "category": category,
                        "uploaded_at": now,
                        "processing_status": PROCESSING_STATUS_PENDING,
                        "processing_attempts": 0,
                        "last_started_at": None,
                        "last_processed_at": None,
                        "last_error": None,
                        "last_result": None,
                    }
                },
                upsert=True,
            )

        # Clean up temporary file
        if temp_path.exists():
            temp_path.unlink()

        logger.info(f"Successfully uploaded {filename} to S3: {upload_result['s3_key']}")

        return jsonify(
            {
                "success": True,
                "message": "File uploaded successfully",
                "s3_key": upload_result["s3_key"],
            }
        ), 200

    except ValueError as e:
        logger.error(f"Validation error during upload: {e}")
        return jsonify({"success": False, "message": str(e)}), 400
    except FileNotFoundError as e:
        logger.error(f"File not found error: {e}")
        return jsonify({"success": False, "message": "File not found"}), 404
    except Exception as e:
        logger.error(f"Error uploading file: {e}")
        return (
            jsonify(
                {
                    "success": False,
                    "message": f"Failed to upload file: {str(e)}",
                }
            ),
            500,
        )
    finally:
        # Clean up temp file if it exists
        if temp_path and temp_path.exists():
            try:
                temp_path.unlink()
            except Exception as e:
                logger.warning(f"Failed to clean up temp file: {e}")


@app.route("/sandbox-data", methods=["GET"])
def sandbox_data():
    """Serve the sample sandbox dataset for download."""
    if not SANDBOX_FILE.exists():
        return (
            jsonify(
                {
                    "success": False,
                    "error": "Sandbox dataset is not available",
                }
            ),
            404,
        )

    try:
        return send_file(
            SANDBOX_FILE,
            as_attachment=True,
            download_name=SANDBOX_FILE.name,
            mimetype="application/json",
        )
    except Exception as exc:
        logger.error(f"Failed to send sandbox data: {exc}")
        return (
            jsonify(
                {
                    "success": False,
                    "error": "Failed to deliver sandbox dataset",
                }
            ),
            500,
        )


@app.route("/sandbox-preview", methods=["GET"])
def sandbox_preview():
    """Render a quick preview of the sandbox sample dataset."""
    if not SANDBOX_FILE.exists():
        return render_template(
            "sandbox_preview.html",
            error="Sandbox dataset is not available yet.",
            headers=[],
            rows=[],
        ), 404

    headers = []
    rows = []
    try:
        with SANDBOX_FILE.open(encoding="utf-8") as jsonfile:
            payload = json.load(jsonfile)
        if isinstance(payload, list):
            rows = payload[:20]
        else:
            rows = [payload]
        headers = sorted(
            {key for row in rows if isinstance(row, dict) for key in row.keys()}
        )
    except Exception as exc:
        logger.error(f"Failed to read sandbox data for preview: {exc}")
        return render_template(
            "sandbox_preview.html",
            error="Failed to load the sandbox dataset preview.",
            headers=headers,
            rows=rows,
        ), 500

    return render_template(
        "sandbox_preview.html",
        headers=headers,
        rows=rows,
    )


@app.route("/api/raw-bucket", methods=["GET"])
def list_raw_bucket():
    """
    List all files in the raw S3 bucket.

    Query Parameters:
        - prefix: Optional prefix to filter files (default: None)
        - limit: Optional limit on number of files to return (default: None, returns all)

    Returns:
        JSON response with list of files and metadata
    """
    if s3_storage is None:
        return (
            jsonify({"success": False, "error": "S3 storage not configured"}),
            500,
        )

    try:
        prefix = request.args.get("prefix", "").strip() or None
        limit = request.args.get("limit", type=int)

        # List all files in raw bucket
        files = s3_storage.list_all_files(
            bucket_name=s3_storage.raw_bucket, prefix=prefix
        )

        # Apply limit if specified
        if limit and limit > 0:
            files = files[:limit]

        # Format response according to plan: {"files": [...]}
        # Add processing status to each file (default to 'pending' for now)
        # TODO: Phase 3 - Track processing status in MongoDB or metadata
        for file in files:
            file["processing_status"] = PROCESSING_STATUS_PENDING

        # Overlay upload history status when MongoDB is available
        history_collection = get_upload_history_collection(mongodb_storage)
        if history_collection is not None and files:
            keys = [file.get("key") for file in files if file.get("key")]
            if keys:
                history_records = history_collection.find(
                    {"s3_key": {"$in": keys}},
                    {"s3_key": 1, "processing_status": 1},
                )
                status_map = {
                    record.get("s3_key"): record.get("processing_status")
                    for record in history_records
                }
                for file in files:
                    s3_key = file.get("key")
                    if s3_key in status_map and status_map[s3_key]:
                        file["processing_status"] = status_map[s3_key]

        # Include additional metadata for convenience
        response = {
            "files": files,
        }

        # Add optional metadata
        if prefix or limit:
            response["metadata"] = {
                "bucket": s3_storage.raw_bucket,
                "total_files": len(files),
            }
            if prefix:
                response["metadata"]["prefix"] = prefix
            if limit:
                response["metadata"]["limit"] = limit
                response["metadata"]["returned"] = len(files)

        logger.info(f"Listed {len(files)} files from raw bucket")
        return jsonify(response), 200

    except Exception as e:
        logger.error(f"Error listing raw bucket: {e}")
        return (
            jsonify(
                {
                    "success": False,
                    "error": f"Failed to list files: {str(e)}",
                }
            ),
            500,
        )


@app.route("/api/upload-history", methods=["GET"])
def list_upload_history():
    """
    List upload history records from MongoDB.

    Query Parameters:
        - status: Optional processing status filter (processing, complete, failed)
        - category: Optional category filter
        - search: Optional search term for filename or S3 key
        - limit: Optional maximum number of records (default: 1000)
    """
    if mongodb_storage is None:
        return (
            jsonify({"success": False, "error": "MongoDB storage not configured"}),
            500,
        )

    history_collection = get_upload_history_collection(mongodb_storage)
    if history_collection is None:
        return (
            jsonify({"success": False, "error": "Upload history collection unavailable"}),
            500,
        )

    try:
        status = request.args.get("status", "").strip()
        category = request.args.get("category", "").strip()
        search = request.args.get("search", "").strip()
        limit = request.args.get("limit", type=int) or 1000
        limit = min(max(limit, 1), 1000)

        query: Dict[str, Any] = {}
        if status:
            query["processing_status"] = status
        if category:
            query["category"] = category
        if search:
            from bson.regex import Regex

            search_regex = Regex(search, "i")
            query["$or"] = [
                {"filename": search_regex},
                {"s3_key": search_regex},
            ]

        cursor = history_collection.find(query).sort("uploaded_at", -1).limit(limit)
        items = list(cursor)

        for item in items:
            if "_id" in item:
                item["_id"] = str(item["_id"])

        return jsonify({"success": True, "items": items, "total": len(items)}), 200

    except Exception as e:
        logger.error(f"Error listing upload history: {e}")
        return (
            jsonify(
                {
                    "success": False,
                    "error": f"Failed to list upload history: {str(e)}",
                }
            ),
            500,
        )


@app.route("/api/process-file", methods=["POST"])
def process_file():
    """
    Process a file with AI extraction.
    
    Request Body (JSON):
        - s3_key: Full S3 key path of the file to process
        - category: Dataset category for the file
    
    Returns:
        JSON response with processing status and results
    """
    if s3_storage is None:
        return (
            jsonify({"success": False, "error": "S3 storage not configured"}),
            500,
        )

    try:
        data = request.get_json()
        if not data or "s3_key" not in data:
            return (
                jsonify({"success": False, "error": "s3_key is required"}),
                400,
            )

        s3_key = data["s3_key"].strip()
        category = data.get("category", "").strip()
        
        if not s3_key:
            return (
                jsonify({"success": False, "error": "s3_key cannot be empty"}),
                400,
            )

        # Validate category
        if category:
            is_valid, error_msg = _validate_category(category)
            if not is_valid:
                return (
                    jsonify({"success": False, "error": error_msg}),
                    400,
                )
        else:
            # Extract category from S3 key if not provided
            parts = s3_key.split("/")
            if len(parts) >= 1:
                category = parts[0]
            else:
                return (
                    jsonify({"success": False, "error": "Category is required"}),
                    400,
                )

        logger.info(f"Processing file: {s3_key} for category: {category}")

        # Update upload history to processing state
        history_collection = get_upload_history_collection(mongodb_storage)
        if history_collection is not None:
            filename = Path(s3_key).name
            now = datetime.now().isoformat()
            history_collection.update_one(
                {"s3_key": s3_key},
                {
                    "$set": {
                        "filename": filename,
                        "category": category,
                        "processing_status": PROCESSING_STATUS_PROCESSING,
                        "last_started_at": now,
                    },
                    "$setOnInsert": {
                        "uploaded_at": now,
                        "last_processed_at": None,
                        "last_error": None,
                        "last_result": None,
                    },
                    "$inc": {"processing_attempts": 1},
                },
                upsert=True,
            )

        # Import here to avoid circular imports
        from pipelines.ai_extraction import process_file as extract_and_store

        # Process file with AI extraction
        result = extract_and_store(s3_key, category)

        if result["success"]:
            if history_collection is not None:
                history_collection.update_one(
                    {"s3_key": s3_key},
                    {
                        "$set": {
                            "processing_status": PROCESSING_STATUS_COMPLETE,
                            "last_processed_at": datetime.now().isoformat(),
                            "last_error": None,
                            "last_result": {
                                "items_extracted": result.get("items_extracted"),
                                "items_stored": result.get("items_stored"),
                                "processing_time_seconds": result.get(
                                    "processing_time_seconds"
                                ),
                                "validation_errors": result.get("validation_errors"),
                                "duplicates_found": result.get("duplicates_found"),
                                "errors": result.get("errors", []),
                            },
                        }
                    },
                )
            return jsonify(
                {
                    "success": True,
                    "message": f"File processed successfully. {result['items_stored']} items extracted and stored.",
                    "s3_key": s3_key,
                    "category": category,
                    "items_extracted": result["items_extracted"],
                    "items_stored": result["items_stored"],
                    "processing_time_seconds": result["processing_time_seconds"],
                    "errors": result.get("errors", []),
                }
            ), 200
        else:
            if history_collection is not None:
                history_collection.update_one(
                    {"s3_key": s3_key},
                    {
                        "$set": {
                            "processing_status": PROCESSING_STATUS_FAILED,
                            "last_processed_at": datetime.now().isoformat(),
                            "last_error": "; ".join(result.get("errors", [])),
                            "last_result": {
                                "items_extracted": result.get("items_extracted"),
                                "items_stored": result.get("items_stored"),
                                "processing_time_seconds": result.get(
                                    "processing_time_seconds"
                                ),
                                "errors": result.get("errors", []),
                            },
                        }
                    },
                )
            # Build detailed error message
            error_count = len(result.get("errors", []))
            error_details = result.get("errors", [])
            base_error = f"Processing completed with errors. {result['items_stored']} items stored, {error_count} error(s)."
            
            if error_details:
                detailed_error = base_error + " " + "; ".join(error_details[:3])  # Show first 3 errors
                if error_count > 3:
                    detailed_error += f" (and {error_count - 3} more)"
            else:
                detailed_error = base_error
            
            return jsonify(
                {
                    "success": False,
                    "error": detailed_error,
                    "s3_key": s3_key,
                    "category": category,
                    "items_extracted": result["items_extracted"],
                    "items_stored": result["items_stored"],
                    "errors": error_details,
                }
            ), 200

    except ValueError as e:
        logger.error(f"Validation error during processing: {e}")
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        logger.error(f"Error processing file: {e}")
        try:
            if "s3_key" in locals():
                history_collection = get_upload_history_collection(mongodb_storage)
                if history_collection is not None:
                    history_collection.update_one(
                        {"s3_key": s3_key},
                        {
                            "$set": {
                                "processing_status": PROCESSING_STATUS_FAILED,
                                "last_processed_at": datetime.now().isoformat(),
                                "last_error": str(e),
                            }
                        },
                    )
        except Exception as history_error:
            logger.warning(f"Failed to update upload history on error: {history_error}")
        return (
            jsonify(
                {
                    "success": False,
                    "error": f"Failed to process file: {str(e)}",
                }
            ),
            500,
        )


@app.route("/api/categories", methods=["GET"])
def list_categories():
    """
    List all available dataset categories.

    Returns:
        JSON response with list of categories
    """
    try:
        categories = _get_allowed_categories()
        return jsonify(
            {
                "success": True,
                "categories": categories,
                "total": len(categories),
            }
        ), 200
    except Exception as e:
        logger.error(f"Error listing categories: {e}")
        return (
            jsonify(
                {
                    "success": False,
                    "error": f"Failed to list categories: {str(e)}",
                }
            ),
            500,
        )


@app.route("/api/raw-bucket/delete", methods=["DELETE"])
def delete_raw_file():
    """
    Delete a file from the raw S3 bucket.

    Request Body (JSON):
        - s3_key: Full S3 key path of the file to delete

    Returns:
        JSON response with success status
    """
    if s3_storage is None:
        return (
            jsonify({"success": False, "error": "S3 storage not configured"}),
            500,
        )

    try:
        data = request.get_json()
        if not data or "s3_key" not in data:
            return (
                jsonify({"success": False, "error": "s3_key is required"}),
                400,
            )

        s3_key = data["s3_key"].strip()
        if not s3_key:
            return (
                jsonify({"success": False, "error": "s3_key cannot be empty"}),
                400,
            )

        # Delete file from raw bucket
        s3_storage.delete_file(s3_storage.raw_bucket, s3_key)
        logger.info(f"Deleted file from raw bucket: {s3_key}")

        return jsonify(
            {
                "success": True,
                "message": f"File deleted successfully: {s3_key}",
            }
        ), 200

    except FileNotFoundError as e:
        logger.warning(f"File not found for deletion: {e}")
        return (
            jsonify({"success": False, "error": str(e)}),
            404,
        )
    except Exception as e:
        logger.error(f"Error deleting file from raw bucket: {e}")
        return (
            jsonify(
                {
                    "success": False,
                    "error": f"Failed to delete file: {str(e)}",
                }
            ),
            500,
        )


@app.route("/api/processed-data", methods=["GET"])
def get_processed_data():
    """
    Get processed data from MongoDB with pagination, filtering, and search.
    
    Query Parameters:
        - category: Filter by upload category
        - primary_type: Filter by primary type
        - content_category: Filter by content category
        - search: Search term (searches across all text fields)
        - page: Page number (default: 1)
        - page_size: Items per page (default: 20)
    
    Returns:
        JSON response with paginated data items
    """
    if mongodb_storage is None:
        return (
            jsonify({"success": False, "error": "MongoDB storage not configured"}),
            500,
        )

    try:
        # Get query parameters
        category = request.args.get("category", "").strip()
        primary_type = request.args.get("primary_type", "").strip()
        content_category = request.args.get("content_category", "").strip()
        search = request.args.get("search", "").strip()
        page = int(request.args.get("page", 1))
        page_size = int(request.args.get("page_size", 20))

        if not category:
            return (
                jsonify({"success": False, "error": "category is required"}),
                400,
            )

        is_valid, error_msg = _validate_category(category)
        if not is_valid:
            return jsonify({"success": False, "error": error_msg}), 400

        # Build MongoDB query
        query = {}
        
        if primary_type:
            query["primary_type"] = primary_type
        if content_category:
            query["content_category"] = content_category
        
        # Search across all string fields in the schema
        if search:
            query.update(build_search_query(category, search))

        # Cap total records per request
        all_items = []
        content_categories = set()
        max_items = int(os.getenv("WEB_MAX_PROCESSED_ITEMS", "1000"))

        items = mongodb_storage.find_documents(
            upload_category=category,
            query=query,
            limit=max_items,
            sort=[("metadata.processed_at", -1)],  # newest first
        )

        for item in items:
            if "_id" in item:
                item["_id"] = str(item["_id"])
            if item.get("content_category"):
                content_categories.add(item["content_category"])
            all_items.append(item)

        # Calculate pagination
        total = len(all_items)
        total_pages = (total + page_size - 1) // page_size
        skip = (page - 1) * page_size
        paginated_items = all_items[skip : skip + page_size]

        return jsonify(
            {
                "success": True,
                "items": paginated_items,
                "total": total,
                "page": page,
                "page_size": page_size,
                "total_pages": total_pages,
                "content_categories": sorted(list(content_categories)),
            }
        ), 200

    except Exception as e:
        logger.error(f"Error fetching processed data: {e}")
        return (
            jsonify(
                {
                    "success": False,
                    "error": f"Failed to fetch processed data: {str(e)}",
                }
            ),
            500,
        )


@app.route("/api/processed-data/<item_id>", methods=["GET"])
def get_processed_data_item(item_id: str):
    """
    Get a single processed data item by ID.
    
    Args:
        item_id: MongoDB document ID
    
    Returns:
        JSON response with the data item
    """
    if mongodb_storage is None:
        return (
            jsonify({"success": False, "error": "MongoDB storage not configured"}),
            500,
        )

    try:
        item, _, error = find_processed_item(
            item_id,
            mongodb_storage,
            _get_allowed_categories(),
            logger,
        )
        if error:
            message, status_code = error
            return jsonify({"success": False, "error": message}), status_code

        if "_id" in item:
            item["_id"] = str(item["_id"])
        return jsonify({"success": True, "item": item}), 200

    except Exception as e:
        logger.error(f"Error fetching processed data item: {e}")
        return (
            jsonify(
                {
                    "success": False,
                    "error": f"Failed to fetch item: {str(e)}",
                }
            ),
            500,
        )


@app.route("/api/processed-data/export", methods=["GET"])
def export_processed_data():
    """
    Export processed data as CSV or JSON.
    
    Query Parameters:
        - format: Export format ('csv' or 'json')
        - category: Filter by category
        - primary_type: Filter by primary type
        - content_category: Filter by content category
        - search: Search term
        - ids: Comma-separated list of item IDs (optional, for specific items)
    
    Returns:
        CSV or JSON file download
    """
    if mongodb_storage is None:
        return (
            jsonify({"success": False, "error": "MongoDB storage not configured"}),
            500,
        )

    try:
        from flask import Response
        import csv
        import io

        export_format = request.args.get("format", "json").lower()
        if export_format not in ["csv", "json"]:
            return (
                jsonify({"success": False, "error": "Format must be 'csv' or 'json'"}),
                400,
            )

        # Get filters
        category = request.args.get("category", "").strip()
        primary_type = request.args.get("primary_type", "").strip()
        content_category = request.args.get("content_category", "").strip()
        search = request.args.get("search", "").strip()
        item_ids = request.args.getlist("ids")

        if not category:
            return (
                jsonify({"success": False, "error": "category is required"}),
                400,
            )

        is_valid, error_msg = _validate_category(category)
        if not is_valid:
            return jsonify({"success": False, "error": error_msg}), 400

        # Build query (same as get_processed_data)
        query = {}
        categories_to_query = [category]

        if primary_type:
            query["primary_type"] = primary_type
        if content_category:
            query["content_category"] = content_category

        if search:
            query.update(build_search_query(category, search))

        # If specific IDs provided, use those
        if item_ids:
            from bson import ObjectId
            from bson.errors import InvalidId
            try:
                query["_id"] = {"$in": [ObjectId(id) for id in item_ids]}
            except InvalidId:
                return (
                    jsonify({"success": False, "error": "Invalid item ID(s) provided"}),
                    400,
                )

        # Collect all items with a hard cap to avoid generating extremely large
        # in‑memory exports. This keeps the endpoint responsive even as the
        # underlying collections grow.
        max_export_items = int(os.getenv("WEB_MAX_EXPORT_ITEMS", "5000"))
        all_items = []

        for cat in categories_to_query:
            if len(all_items) >= max_export_items:
                break

            # Use the remaining export budget for this category.
            per_cat_limit = max_export_items - len(all_items)

            try:
                items = mongodb_storage.find_documents(
                    upload_category=cat,
                    query=query,
                    limit=per_cat_limit,
                    sort=[("metadata.processed_at", -1)],
                )
                for item in items:
                    if "_id" in item:
                        item["_id"] = str(item["_id"])
                    all_items.append(item)
            except Exception as e:
                logger.warning(f"Failed to query category {cat}: {e}")
                continue

        if export_format == "json":
            import json
            return Response(
                json.dumps(all_items, indent=2, default=str),
                mimetype="application/json",
                headers={"Content-Disposition": "attachment; filename=processed_data.json"},
            )
        else:  # CSV
            if not all_items:
                return Response(
                    "No data to export",
                    mimetype="text/plain",
                    status=404,
                )

            # Flatten nested structures for CSV
            output = io.StringIO()
            
            # Get all unique field names
            fieldnames = set()
            for item in all_items:
                fieldnames.update(flatten_dict(item).keys())
            
            fieldnames = sorted(list(fieldnames))
            writer = csv.DictWriter(output, fieldnames=fieldnames)
            writer.writeheader()
            
            for item in all_items:
                flat_item = flatten_dict(item)
                writer.writerow(flat_item)

            return Response(
                output.getvalue(),
                mimetype="text/csv",
                headers={"Content-Disposition": "attachment; filename=processed_data.csv"},
            )

    except Exception as e:
        logger.error(f"Error exporting processed data: {e}")
        return (
            jsonify(
                {
                    "success": False,
                    "error": f"Failed to export data: {str(e)}",
                }
            ),
            500,
        )


@app.route("/api/processed-data/<item_id>/review", methods=["POST"])
def update_review_status(item_id: str):
    """
    Update review status of a processed data item.
    
    Request Body (JSON):
        - status: Review status ("pending", "in_review", "approved", "rejected", "needs_review")
        - reviewed_by: User who reviewed (optional)
        - comment: Optional comment
    
    Returns:
        JSON response with updated document
    """
    if mongodb_storage is None:
        return (
            jsonify({"success": False, "error": "MongoDB storage not configured"}),
            500,
        )

    try:
        from bson import ObjectId

        data = request.get_json() or {}
        status = data.get("status", "").strip()
        reviewed_by = data.get("reviewed_by", "").strip() or None
        comment = data.get("comment", "").strip() or None

        if not status:
            return (
                jsonify({"success": False, "error": "status is required"}),
                400,
            )

        valid_statuses = ["pending", "in_review", "approved", "rejected", "needs_review"]
        if status not in valid_statuses:
            return (
                jsonify(
                    {
                        "success": False,
                        "error": f"Invalid status. Must be one of: {valid_statuses}",
                    }
                ),
                400,
            )

        item, category, error = find_processed_item(
            item_id,
            mongodb_storage,
            _get_allowed_categories(),
            logger,
        )
        if error:
            message, status_code = error
            return jsonify({"success": False, "error": message}), status_code

        # Update review status
        item = ReviewWorkflow.mark_reviewed(item, status, reviewed_by, comment)

        # Update in MongoDB
        mongodb_storage.update_document(
            upload_category=category,
            query={"_id": ObjectId(item_id)},
            update={"$set": {"review": item["review"]}},
        )

        # Convert ObjectId to string
        if "_id" in item:
            item["_id"] = str(item["_id"])

        return jsonify({"success": True, "item": item}), 200

    except Exception as e:
        logger.error(f"Error updating review status: {e}")
        return (
            jsonify(
                {
                    "success": False,
                    "error": f"Failed to update review status: {str(e)}",
                }
            ),
            500,
        )


@app.route("/api/processed-data/<item_id>/comment", methods=["POST"])
def add_comment(item_id: str):
    """
    Add a comment to a processed data item.
    
    Request Body (JSON):
        - comment: Comment text (required)
        - added_by: User who added comment (optional)
    
    Returns:
        JSON response with updated document
    """
    if mongodb_storage is None:
        return (
            jsonify({"success": False, "error": "MongoDB storage not configured"}),
            500,
        )

    try:
        from bson import ObjectId

        data = request.get_json() or {}
        comment = data.get("comment", "").strip()
        added_by = data.get("added_by", "").strip() or None

        if not comment:
            return (
                jsonify({"success": False, "error": "comment is required"}),
                400,
            )

        item, category, error = find_processed_item(
            item_id,
            mongodb_storage,
            _get_allowed_categories(),
            logger,
        )
        if error:
            message, status_code = error
            return jsonify({"success": False, "error": message}), status_code

        # Add comment
        item = ReviewWorkflow.add_comment(item, comment, added_by)

        # Update in MongoDB
        mongodb_storage.update_document(
            upload_category=category,
            query={"_id": ObjectId(item_id)},
            update={"$set": {"review": item["review"]}},
        )

        # Convert ObjectId to string
        if "_id" in item:
            item["_id"] = str(item["_id"])

        return jsonify({"success": True, "item": item}), 200

    except Exception as e:
        logger.error(f"Error adding comment: {e}")
        return (
            jsonify(
                {
                    "success": False,
                    "error": f"Failed to add comment: {str(e)}",
                }
            ),
            500,
        )


@app.route("/api/processed-data/<item_id>", methods=["PUT"])
def update_processed_data_item(item_id: str):
    """
    Update a processed data item (for manual editing).
    
    Request Body (JSON):
        - fields: Dictionary of fields to update
    
    Returns:
        JSON response with updated document
    """
    if mongodb_storage is None:
        return (
            jsonify({"success": False, "error": "MongoDB storage not configured"}),
            500,
        )

    try:
        from bson import ObjectId

        data = request.get_json() or {}
        fields_to_update = data.get("fields", {})

        if not fields_to_update:
            return (
                jsonify({"success": False, "error": "fields to update are required"}),
                400,
            )

        item, category, error = find_processed_item(
            item_id,
            mongodb_storage,
            _get_allowed_categories(),
            logger,
        )
        if error:
            message, status_code = error
            return jsonify({"success": False, "error": message}), status_code

        # Update fields (excluding protected fields)
        protected_fields = ["_id", "source_file", "upload_category", "secondary_type"]
        update_dict = {}

        for key, value in fields_to_update.items():
            if key not in protected_fields:
                update_dict[key] = value

        if not update_dict:
            return (
                jsonify({"success": False, "error": "No valid fields to update"}),
                400,
            )

        # Add edit history
        from datetime import datetime

        if "edit_history" not in item:
            item["edit_history"] = []

        item["edit_history"].append(
            {
                "edited_at": datetime.now().isoformat(),
                "edited_by": data.get("edited_by"),
                "fields_changed": list(update_dict.keys()),
            }
        )

        # Update in MongoDB
        update_dict["edit_history"] = item["edit_history"]
        mongodb_storage.update_document(
            upload_category=category,
            query={"_id": ObjectId(item_id)},
            update={"$set": update_dict},
        )

        # Fetch updated document
        updated_items = mongodb_storage.find_documents(
            upload_category=category,
            query={"_id": ObjectId(item_id)},
            limit=1,
        )

        if updated_items:
            updated_item = updated_items[0]
            if "_id" in updated_item:
                updated_item["_id"] = str(updated_item["_id"])
            return jsonify({"success": True, "item": updated_item}), 200
        else:
            return (
                jsonify({"success": False, "error": "Failed to retrieve updated item"}),
                500,
            )

    except Exception as e:
        logger.error(f"Error updating item: {e}")
        return (
            jsonify(
                {
                    "success": False,
                    "error": f"Failed to update item: {str(e)}",
                }
            ),
            500,
        )


if __name__ == "__main__":
    # Get port from environment or use default
    port = int(os.getenv("FLASK_PORT", 5000))
    debug = os.getenv("FLASK_ENV") == "development" or os.getenv("DEBUG", "false").lower() == "true"

    logger.info(f"Starting Flask application on port {port}")
    logger.info(f"Debug mode: {debug}")
    logger.info(f"Raw bucket: {s3_storage.raw_bucket if s3_storage else 'Not configured'}")

    app.run(host="0.0.0.0", port=port, debug=debug)

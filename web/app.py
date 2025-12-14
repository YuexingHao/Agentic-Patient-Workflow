#!/usr/bin/env python3
"""
Flask web application for Novitas Data Processing Pipeline.

Provides web interface for:
- Uploading files to S3
- Viewing raw bucket contents
- Viewing curated bucket contents
"""

import logging
import os
from pathlib import Path
from typing import Dict, Any, Tuple

from flask import Flask, request, jsonify, render_template
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

from config.config_loader import ConfigLoader
from scripts.upload_tool import UploadTool
from utils.logging_config import setup_logging
from utils.s3_storage import S3Storage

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


def get_allowed_categories() -> list:
    """Get list of allowed dataset categories from config."""
    if config_loader is None:
        return []
    try:
        return config_loader.list_datasets()
    except Exception as e:
        logger.warning(f"Failed to load categories: {e}")
        return []


def validate_category(category: str) -> Tuple[bool, str]:
    """
    Validate that a category exists in the configuration.

    Args:
        category: Category name to validate

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not category:
        return False, "Category is required"

    allowed_categories = get_allowed_categories()
    if allowed_categories and category not in allowed_categories:
        return (
            False,
            f"Category '{category}' not found. Available categories: {', '.join(allowed_categories)}",
        )

    return True, ""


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
    categories = get_allowed_categories()
    return render_template("index.html", categories=categories)


@app.route("/raw-bucket")
def raw_bucket_page():
    """Page displaying raw bucket contents."""
    return render_template("raw_bucket.html")


@app.route("/curated-bucket")
def curated_bucket_page():
    """Page displaying curated bucket contents."""
    return render_template("curated_bucket.html")


@app.route("/api/health", methods=["GET"])
def health_check():
    """Health check endpoint."""
    status = {
        "status": "healthy",
        "s3_configured": s3_storage is not None,
        "config_loaded": config_loader is not None,
    }
    if s3_storage:
        status["raw_bucket"] = s3_storage.raw_bucket
        status["processed_bucket"] = s3_storage.processed_bucket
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
        allowed_categories = get_allowed_categories()
        if allowed_categories:
            category = allowed_categories[0]
        else:
            return jsonify({"success": False, "message": "No dataset categories configured"}), 400

    # Validate category exists in config
    is_valid, error_msg = validate_category(category)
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

        # Use UploadTool for proper validation and pipeline integration
        upload_tool = UploadTool(category, output_directory="data")
        
        # Upload file (this includes validation, classification, and S3 upload)
        upload_result = upload_tool.upload_file(temp_path)

        # Process upload through pipeline (creates metadata, versioning, etc.)
        upload_tool.process_upload([upload_result])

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


@app.route("/api/curated-bucket", methods=["GET"])
def list_curated_bucket():
    """
    List all files in the curated (processed) S3 bucket.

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

        # List all files in curated bucket
        files = s3_storage.list_all_files(
            bucket_name=s3_storage.processed_bucket, prefix=prefix
        )

        # Apply limit if specified
        if limit and limit > 0:
            files = files[:limit]

        # Format response according to plan: {"files": [...]}
        # Include additional metadata for convenience
        response = {
            "files": files,
        }

        # Add optional metadata
        if prefix or limit:
            response["metadata"] = {
                "bucket": s3_storage.processed_bucket,
                "total_files": len(files),
            }
            if prefix:
                response["metadata"]["prefix"] = prefix
            if limit:
                response["metadata"]["limit"] = limit
                response["metadata"]["returned"] = len(files)

        logger.info(f"Listed {len(files)} files from curated bucket")
        return jsonify(response), 200

    except Exception as e:
        logger.error(f"Error listing curated bucket: {e}")
        return (
            jsonify(
                {
                    "success": False,
                    "error": f"Failed to list files: {str(e)}",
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
        categories = get_allowed_categories()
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


if __name__ == "__main__":
    # Get port from environment or use default
    port = int(os.getenv("FLASK_PORT", 5000))
    debug = os.getenv("FLASK_ENV") == "development" or os.getenv("DEBUG", "false").lower() == "true"

    logger.info(f"Starting Flask application on port {port}")
    logger.info(f"Debug mode: {debug}")
    logger.info(f"Raw bucket: {s3_storage.raw_bucket if s3_storage else 'Not configured'}")
    logger.info(f"Processed bucket: {s3_storage.processed_bucket if s3_storage else 'Not configured'}")

    app.run(host="0.0.0.0", port=port, debug=debug)

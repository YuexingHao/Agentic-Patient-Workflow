"""Shared helpers for the Flask web app."""

from functools import lru_cache
from typing import Any, Dict, List, Optional, Tuple, get_args, get_origin

from config.mongodb_schemas import get_schema


def get_upload_history_collection(mongodb_storage):
    """Get MongoDB collection for upload history."""
    if mongodb_storage is None:
        return None
    return mongodb_storage.database["upload_history"]


def is_string_type(type_def: Any) -> bool:
    """Return True if a schema field represents a string or list of strings."""
    if type_def is str:
        return True
    origin = get_origin(type_def)
    if origin is None:
        return False
    args = get_args(type_def)
    if origin in (list, List):
        return any(arg is str for arg in args)
    if origin is dict:
        return False
    if origin is tuple:
        return any(is_string_type(arg) for arg in args)
    return any(is_string_type(arg) for arg in args)


def extract_string_fields(schema: Dict[str, Any], prefix: str = "") -> List[str]:
    """Recursively extract string field paths from a schema dict."""
    fields: List[str] = []
    for key, value in schema.items():
        path = f"{prefix}{key}" if not prefix else f"{prefix}.{key}"
        if isinstance(value, dict):
            fields.extend(extract_string_fields(value, path))
            continue
        if is_string_type(value):
            fields.append(path)
    return fields


@lru_cache(maxsize=32)
def get_searchable_fields(category: str) -> Tuple[str, ...]:
    """Get searchable string fields for a category schema."""
    schema = get_schema(category)
    fields = extract_string_fields(schema)
    return tuple(sorted(set(fields)))


def build_search_query(category: str, search: str) -> Dict[str, Any]:
    """Build a MongoDB search query over all string fields in the schema."""
    from bson.regex import Regex

    search_fields = get_searchable_fields(category)
    search_regex = Regex(search, "i")
    or_clauses = [{"search_text": search_regex}]
    or_clauses.extend([{field: search_regex} for field in search_fields])
    return {"$or": or_clauses}


def get_allowed_categories(config_loader, logger) -> List[str]:
    """Get list of allowed dataset categories from config."""
    if config_loader is None:
        return []
    try:
        return config_loader.list_datasets()
    except Exception as e:
        logger.warning(f"Failed to load categories: {e}")
        return []


def validate_category(category: str, config_loader, logger) -> Tuple[bool, str]:
    """
    Validate that a category exists in the configuration.

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not category:
        return False, "Category is required"

    allowed_categories = get_allowed_categories(config_loader, logger)
    if allowed_categories and category not in allowed_categories:
        return (
            False,
            f"Category '{category}' not found. Available categories: {', '.join(allowed_categories)}",
        )

    return True, ""


def find_processed_item(
    item_id: str,
    mongodb_storage,
    categories: List[str],
    logger,
) -> Tuple[Optional[Dict[str, Any]], Optional[str], Optional[Tuple[str, int]]]:
    """Find a processed item by ID across all categories."""
    from bson import ObjectId
    from bson.errors import InvalidId

    try:
        object_id = ObjectId(item_id)
    except InvalidId:
        return None, None, ("Invalid item ID", 400)

    for category in categories:
        try:
            items = mongodb_storage.find_documents(
                upload_category=category,
                query={"_id": object_id},
                limit=1,
            )
            if items:
                return items[0], category, None
        except Exception as e:
            logger.warning(f"Error searching category {category}: {e}")
            continue

    return None, None, ("Item not found", 404)


def flatten_dict(data: Dict[str, Any], parent_key: str = "", sep: str = ".") -> Dict[str, Any]:
    """Flatten a nested dictionary."""
    items: List[Tuple[str, Any]] = []
    for key, value in data.items():
        new_key = f"{parent_key}{sep}{key}" if parent_key else key
        if isinstance(value, dict):
            items.extend(flatten_dict(value, new_key, sep=sep).items())
        elif isinstance(value, list):
            import json

            items.append((new_key, json.dumps(value, default=str)))
        else:
            items.append((new_key, value))
    return dict(items)

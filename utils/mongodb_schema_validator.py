#!/usr/bin/env python3
"""
MongoDB JSON Schema validator utility.

Converts Python schema definitions to MongoDB JSON Schema format for collection validation.
"""

import logging
from typing import Any, Dict, List, Optional, get_origin, get_args

from config.mongodb_schemas import (
    SCHEMA_MAP,
    get_medical_dictionaries_schema,
    get_clinical_data_schema,
    get_reference_data_schema,
    get_medical_conversations_schema,
    get_epidemiology_data_schema,
)

logger = logging.getLogger(__name__)


# Type mapping: Python types -> MongoDB BSON types
PYTHON_TO_BSON_TYPE = {
    str: "string",
    int: "int",
    float: "double",
    bool: "bool",
    dict: "object",
    list: "array",
    type(None): "null",
}


def python_type_to_bson_type(python_type: Any) -> str:
    """
    Convert Python type to MongoDB BSON type string.
    
    Args:
        python_type: Python type (can be a class, typing construct, etc.)
        
    Returns:
        MongoDB BSON type string
    """
    # Handle typing.Optional
    origin = get_origin(python_type)
    if origin is Optional or (origin is type(None)):
        args = get_args(python_type)
        if args:
            # Optional[T] -> T
            return python_type_to_bson_type(args[0])
    
    # Handle typing.List
    if origin is list:
        args = get_args(python_type)
        if args:
            return "array"
        return "array"
    
    # Handle typing.Dict
    if origin is dict:
        return "object"
    
    # Direct type mapping
    if python_type in PYTHON_TO_BSON_TYPE:
        return PYTHON_TO_BSON_TYPE[python_type]
    
    # Default to object for unknown types
    return "object"


def is_optional_field(field_type: Any) -> bool:
    """
    Check if a field type is Optional.
    
    Args:
        field_type: Python type
        
    Returns:
        True if field is optional
    """
    origin = get_origin(field_type)
    return origin is Optional or origin is type(None)


def convert_schema_to_json_schema(
    schema: Dict[str, Any],
    upload_category: str
) -> Dict[str, Any]:
    """
    Convert Python schema dictionary to MongoDB JSON Schema format.
    
    Args:
        schema: Python schema dictionary
        upload_category: Upload category name
        
    Returns:
        MongoDB JSON Schema dictionary
    """
    required_fields = []
    properties = {}
    
    # Define valid enum values
    valid_upload_categories = [
        "medical-dictionaries",
        "clinical-data",
        "reference-data",
        "medical-conversations",
        "epidemiology-data",
    ]
    
    valid_primary_types = ["structured", "unstructured_text", "semi_structured"]
    
    # Map upload category to expected secondary_type
    secondary_type_map = {
        "medical-dictionaries": "medical_dictionaries",
        "clinical-data": "clinical_data",
        "reference-data": "reference_data",
        "medical-conversations": "medical_conversations",
        "epidemiology-data": "epidemiology_data",
    }
    
    # Process each field in the schema
    for field_name, field_type in schema.items():
        # Skip if it's a nested dict that we'll handle separately
        if field_name == "metadata" and isinstance(field_type, dict):
            # Handle metadata as nested object
            metadata_properties = {}
            metadata_required = []
            
            for meta_field, meta_type in field_type.items():
                if not is_optional_field(meta_type):
                    metadata_required.append(meta_field)
                
                bson_type = python_type_to_bson_type(meta_type)
                metadata_properties[meta_field] = {"bsonType": bson_type}
            
            properties["metadata"] = {
                "bsonType": "object",
                "properties": metadata_properties,
                "required": metadata_required,
            }
            required_fields.append("metadata")
            continue
        
        # Check if field is required (not Optional)
        if not is_optional_field(field_type):
            required_fields.append(field_name)
        
        # Convert type
        bson_type = python_type_to_bson_type(field_type)
        field_schema = {"bsonType": bson_type}
        
        # Add enum validation for specific fields
        if field_name == "upload_category":
            field_schema["enum"] = valid_upload_categories
        elif field_name == "primary_type":
            field_schema["enum"] = valid_primary_types
        elif field_name == "secondary_type":
            expected_secondary = secondary_type_map.get(upload_category)
            if expected_secondary:
                field_schema["enum"] = [expected_secondary]
        
        # Handle content_category enum based on upload_category
        if field_name == "content_category":
            content_categories = {
                "medical-dictionaries": ["codes", "terminology"],
                "clinical-data": ["test_results", "reports", "clinical_notes"],
                "reference-data": [
                    "guidelines_protocols",
                    "drug_information",
                    "educational_materials",
                    "research_publications",
                    "clinical_trials",
                ],
                "medical-conversations": ["patient_interactions", "provider_interactions"],
                "epidemiology-data": ["surveillance", "public_health_reports", "statistics"],
            }
            valid_categories = content_categories.get(upload_category, [])
            if valid_categories:
                field_schema["enum"] = valid_categories
        
        properties[field_name] = field_schema
    
    # Build MongoDB JSON Schema
    json_schema = {
        "$jsonSchema": {
            "bsonType": "object",
            "required": required_fields,
            "properties": properties,
        }
    }
    
    return json_schema


def get_collection_json_schema(upload_category: str) -> Dict[str, Any]:
    """
    Get MongoDB JSON Schema for a specific upload category.
    
    Args:
        upload_category: Upload category (e.g., "medical-dictionaries")
        
    Returns:
        MongoDB JSON Schema dictionary
    """
    schema_func = SCHEMA_MAP.get(upload_category)
    if not schema_func:
        raise ValueError(
            f"Unknown upload category: {upload_category}. "
            f"Valid categories: {list(SCHEMA_MAP.keys())}"
        )
    
    python_schema = schema_func()
    json_schema = convert_schema_to_json_schema(python_schema, upload_category)
    
    return json_schema


def get_all_collection_schemas() -> Dict[str, Dict[str, Any]]:
    """
    Get MongoDB JSON Schemas for all collections.
    
    Returns:
        Dictionary mapping collection names to JSON schemas
    """
    collection_map = {
        "medical-dictionaries": "medical_dictionaries",
        "clinical-data": "clinical_data",
        "reference-data": "reference_data",
        "medical-conversations": "medical_conversations",
        "epidemiology-data": "epidemiology_data",
    }
    
    schemas = {}
    for upload_category, collection_name in collection_map.items():
        try:
            json_schema = get_collection_json_schema(upload_category)
            schemas[collection_name] = json_schema
        except Exception as e:
            logger.error(f"Failed to generate schema for {collection_name}: {e}")
            raise
    
    return schemas


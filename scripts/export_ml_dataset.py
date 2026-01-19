#!/usr/bin/env python3
"""
Export structured MongoDB data to JSONL for ML pipelines.

Examples:
  python scripts/export_ml_dataset.py --category clinical-data --output /tmp/clinical.jsonl
  python scripts/export_ml_dataset.py --category medical-conversations --output /tmp/convos.jsonl --limit 100
"""

import argparse
import json
from typing import Any, Dict, Iterable, List, Optional

from dotenv import load_dotenv

from utils.logging_config import setup_logging
from utils.mongodb_storage import MongoDBStorage

load_dotenv()
setup_logging()


def _strip_non_payload_fields(document: Dict[str, Any]) -> Dict[str, Any]:
    exclude = {
        "_id",
        "metadata",
        "review",
        "validation_errors",
        "duplicate_info",
        "search_text",
    }
    return {k: v for k, v in document.items() if k not in exclude}


def _build_input_text(document: Dict[str, Any]) -> str:
    # Prefer category-specific primary text fields.
    candidates = [
        document.get("note_text"),
        document.get("report_text"),
        document.get("abstract"),
        document.get("content"),
        document.get("summary"),
        document.get("findings"),
        document.get("impression"),
    ]

    conversation = document.get("conversation")
    if isinstance(conversation, list) and conversation:
        turns = []
        for turn in conversation:
            if isinstance(turn, dict) and turn.get("speaker") and turn.get("text"):
                turns.append(f"{turn['speaker']}: {turn['text']}")
        if turns:
            candidates.append("\n".join(turns))

    for value in candidates:
        if isinstance(value, str) and value.strip():
            return value.strip()

    search_text = document.get("search_text")
    if isinstance(search_text, str) and search_text.strip():
        return search_text.strip()

    return json.dumps(_strip_non_payload_fields(document), default=str)


def _format_record(document: Dict[str, Any]) -> Dict[str, Any]:
    record = {
        "id": str(document.get("_id", "")),
        "category": document.get("upload_category"),
        "content_category": document.get("content_category"),
        "primary_type": document.get("primary_type"),
        "source_file": document.get("source_file"),
        "input_text": _build_input_text(document),
        "output_json": _strip_non_payload_fields(document),
    }
    return record


def _iter_documents(
    storage: MongoDBStorage,
    category: str,
    limit: Optional[int] = None,
) -> Iterable[Dict[str, Any]]:
    collection_name = storage._get_collection_name(category)
    collection = storage.database[collection_name]
    cursor = collection.find({}).sort("metadata.processed_at", -1)
    if limit is not None:
        cursor = cursor.limit(limit)

    for doc in cursor:
        yield doc


def export_jsonl(category: str, output: str, limit: Optional[int]) -> None:
    storage = MongoDBStorage()
    output_path = output

    with open(output_path, "w", encoding="utf-8") as f:
        for doc in _iter_documents(storage, category, limit=limit):
            record = _format_record(doc)
            f.write(json.dumps(record, ensure_ascii=False) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Export structured data to JSONL")
    parser.add_argument("--category", required=True, help="Dataset category")
    parser.add_argument("--output", required=True, help="Output JSONL path")
    parser.add_argument("--limit", type=int, help="Limit number of records")
    args = parser.parse_args()

    export_jsonl(args.category, args.output, args.limit)
    print(f"Exported JSONL to {args.output}")


if __name__ == "__main__":
    main()

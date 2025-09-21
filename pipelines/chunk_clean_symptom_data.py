#!/usr/bin/env python3
"""
Chunking and cleaning pipeline for symptom-data.

Reads raw JSON files and produces cleaned text chunks in data/symptom-data/interim.
"""

import json
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def clean_text(text: str) -> str:
    if not isinstance(text, str):
        return ""
    return " ".join(text.strip().split())


def run(input_dir: str = "data/symptom-data/raw", output_dir: str = "data/symptom-data/interim") -> None:
    input_path = Path(input_dir)
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    chunks = []
    for json_file in sorted(input_path.glob("*.json")):
        try:
            data = json.loads(json_file.read_text())
        except Exception:
            logger.warning("Skipping non-JSON file: %s", json_file)
            continue

        # Basic heuristics for our example files
        if isinstance(data, dict):
            # guidelines or icd10 dicts
            for key, value in data.items():
                content = clean_text(json.dumps({key: value}))
                if content:
                    chunks.append({"source": json_file.name, "text": content})
        elif isinstance(data, list):
            for item in data:
                content = clean_text(json.dumps(item))
                if content:
                    chunks.append({"source": json_file.name, "text": content})

    # Write a simple JSONL of chunks
    out_file = output_path / "chunks.jsonl"
    with out_file.open("w", encoding="utf-8") as f:
        for chunk in chunks:
            f.write(json.dumps(chunk) + "\n")

    logger.info("Wrote %d chunks to %s", len(chunks), out_file)


if __name__ == "__main__":
    run()



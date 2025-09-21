#!/usr/bin/env python3
"""
Split pipeline for symptom-data.

Reads interim chunks and produces dataset splits under datasets/symptom-data
in a trivial JSONL format to satisfy the training loader placeholder.
"""

import json
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def run(interim_dir: str = "data/symptom-data/interim", datasets_dir: str = "datasets/symptom-data") -> None:
    chunks_path = Path(interim_dir) / "chunks.jsonl"
    output_root = Path(datasets_dir)
    (output_root / "train").mkdir(parents=True, exist_ok=True)
    (output_root / "validation").mkdir(parents=True, exist_ok=True)
    (output_root / "test").mkdir(parents=True, exist_ok=True)

    data = []
    if chunks_path.exists():
        for line in chunks_path.read_text().splitlines():
            obj = json.loads(line)
            data.append({"text": obj.get("text", ""), "label": 0})
    else:
        logger.warning("No chunks found at %s", chunks_path)

    # naive split: 80/10/10
    n = len(data)
    n_train = int(n * 0.8)
    n_val = int(n * 0.1)
    train, val, test = data[:n_train], data[n_train:n_train+n_val], data[n_train+n_val:]

    def write_split(split_name: str, items):
        out_file = output_root / split_name / f"{split_name}.jsonl"
        with out_file.open("w", encoding="utf-8") as f:
            for ex in items:
                f.write(json.dumps(ex) + "\n")
        logger.info("Wrote %d records to %s", len(items), out_file)

    write_split("train", train)
    write_split("validation", val)
    write_split("test", test)


if __name__ == "__main__":
    run()



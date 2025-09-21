#!/usr/bin/env python3
"""
Embedding pipeline for symptom-data.

Loads cleaned chunks and writes simple numeric vectors to vector_store/symptom-data.
This is a stub that simulates embeddings to enable pipeline flow.
"""

import json
import logging
from hashlib import md5
from pathlib import Path
from typing import List

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def fake_embed(text: str, dim: int = 16) -> List[float]:
    h = md5(text.encode("utf-8")).digest()
    # Produce dim floats from hash bytes
    values = [b / 255.0 for b in h[:dim]]
    # pad if needed
    if len(values) < dim:
        values += [0.0] * (dim - len(values))
    return values


def run(input_dir: str = "data/symptom-data/interim", output_dir: str = "vector_store/symptom-data") -> None:
    input_path = Path(input_dir) / "chunks.jsonl"
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    if not input_path.exists():
        logger.error("Input chunks not found: %s", input_path)
        raise SystemExit(1)

    out_file = output_path / "embeddings.jsonl"
    count = 0
    with input_path.open("r", encoding="utf-8") as fin, out_file.open("w", encoding="utf-8") as fout:
        for line in fin:
            obj = json.loads(line)
            vec = fake_embed(obj.get("text", ""))
            fout.write(json.dumps({"source": obj.get("source"), "embedding": vec}) + "\n")
            count += 1

    logger.info("Wrote %d embeddings to %s", count, out_file)


if __name__ == "__main__":
    run()



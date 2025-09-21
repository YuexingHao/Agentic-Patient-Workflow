#!/usr/bin/env python3
"""
Minimal evaluation stub.

Evaluates a model family by reading a dataset directory and writing a
results file. This is a placeholder to allow DVC stages to complete.
"""

import json
import logging
import os
from pathlib import Path

import click

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@click.command()
@click.option("--model-family", required=True, type=str, help="Model family name, e.g., bert-small or gpt-light")
def main(model_family: str):
    results_dir = Path("evaluation/results") / model_family
    results_dir.mkdir(parents=True, exist_ok=True)

    results = {
        "model_family": model_family,
        "accuracy": 0.0,
        "f1": 0.0,
        "notes": "Placeholder evaluation results",
    }

    out_file = results_dir / "metrics.json"
    out_file.write_text(json.dumps(results, indent=2))
    logger.info("Wrote evaluation results to %s", out_file)


if __name__ == "__main__":
    main()



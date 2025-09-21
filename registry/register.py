#!/usr/bin/env python3
"""
Minimal registry stub.

Simulates model registration by copying evaluation results into a
registry directory with a marker file.
"""

import json
import logging
from pathlib import Path

import click

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@click.command()
@click.option("--model-family", required=True, type=str, help="Model family name")
def main(model_family: str):
    eval_dir = Path("evaluation/results") / model_family
    metrics_path = eval_dir / "metrics.json"
    if not metrics_path.exists():
        raise SystemExit(f"Missing evaluation results at {metrics_path}")

    registry_dir = Path("registry/models") / model_family
    registry_dir.mkdir(parents=True, exist_ok=True)

    # copy metrics into registry for traceability
    metrics = json.loads(metrics_path.read_text())
    (registry_dir / "metrics.json").write_text(json.dumps(metrics, indent=2))
    (registry_dir / "REGISTERED").write_text("ok\n")

    logger.info("Registered model family '%s' into %s", model_family, registry_dir)


if __name__ == "__main__":
    main()



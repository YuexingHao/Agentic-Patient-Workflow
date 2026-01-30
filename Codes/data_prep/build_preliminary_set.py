#!/usr/bin/env python3
"""
Build preliminary testing set: from test-cases-meta.json, randomly select 2 rows
per unique body_part and save to Dataset/preliminary_testing/preliminary_testing.json and .csv.
Run from project root: python Codes/data_prep/build_preliminary_set.py
"""

import csv
import json
import random
from pathlib import Path
from collections import defaultdict

# Script lives in Codes/data_prep/; project root is two levels up
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DATASET_DIR = PROJECT_ROOT / "Dataset"
PRELIMINARY_TESTING_DIR = DATASET_DIR / "preliminary_testing"
META_JSON = DATASET_DIR / "raw_data_analysis" / "test-cases-meta.json"
PRELIMINARY_JSON = PRELIMINARY_TESTING_DIR / "preliminary_testing.json"
PRELIMINARY_CSV = PRELIMINARY_TESTING_DIR / "preliminary_testing.csv"

# Fixed seed for reproducible random selection
RANDOM_SEED = 42


def main():
    if not META_JSON.is_file():
        print(f"Meta file not found: {META_JSON}")
        print("Run: python Codes/data_prep/build_test_cases_meta.py")
        return

    with open(META_JSON, encoding="utf-8") as f:
        rows = json.load(f)

    if not rows:
        print("No rows in test-cases-meta.json.")
        return

    # Group by body_part
    by_body = defaultdict(list)
    for row in rows:
        by_body[row.get("body_part", "")].append(row)

    # Select 2 per body_part (or fewer if not enough)
    random.seed(RANDOM_SEED)
    selected = []
    for body_part in sorted(by_body.keys()):
        pool = by_body[body_part]
        n = min(2, len(pool))
        selected.extend(random.sample(pool, n))

    # Sort by body_part then file for consistent output
    selected.sort(key=lambda r: (r.get("body_part", ""), r.get("file", "")))

    # Write JSON
    PRELIMINARY_TESTING_DIR.mkdir(parents=True, exist_ok=True)
    with open(PRELIMINARY_JSON, "w", encoding="utf-8") as f:
        json.dump(selected, f, indent=2, ensure_ascii=False)
    print(f"Wrote {PRELIMINARY_JSON} ({len(selected)} rows)")

    # Write CSV (same columns as meta)
    fieldnames = list(selected[0].keys()) if selected else []
    with open(PRELIMINARY_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(selected)
    print(f"Wrote {PRELIMINARY_CSV} ({len(selected)} rows)")


if __name__ == "__main__":
    main()

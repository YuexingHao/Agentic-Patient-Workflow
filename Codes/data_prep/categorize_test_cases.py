#!/usr/bin/env python3
"""
Categorize test-case JSON files into subfolders by body part (ANKLE, CERVICAL, ELBOW, HIP, KNEE, etc.).
Run from project root: python Codes/data_prep/categorize_test_cases.py
"""

import os
import re
from pathlib import Path

# Script lives in Codes/data_prep/; project root is two levels up
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
TEST_CASES_DIR = PROJECT_ROOT / "test-cases"

# Known body parts from MRI-{BODY_PART}-{OUTCOME}-{N}.json naming
BODY_PARTS = {"ANKLE", "CERVICAL", "ELBOW", "HIP", "KNEE", "LUMBAR", "PELVIS", "SHOULDER", "THORACIC"}

# Pattern: MRI-{BODY_PART}-{OUTCOME}-{N}[_suffix].json (OUTCOME can be APPROVE, DENY, MORE-INFO, etc.)
FILE_PATTERN = re.compile(r"^MRI-(.+?)-[\w-]+-\d+.*\.json$", re.IGNORECASE)


def get_body_part(filename: str) -> str | None:
    """Extract body part from filename like MRI-ANKLE-APPROVE-1.json or MRI-CERVICAL-DENY-5_revised.json."""
    match = FILE_PATTERN.match(filename)
    if not match:
        return None
    part = match.group(1).upper()
    return part if part in BODY_PARTS else None


def main():
    if not TEST_CASES_DIR.is_dir():
        print(f"Test cases directory not found: {TEST_CASES_DIR}")
        return

    moved = 0
    skipped = 0

    for item in TEST_CASES_DIR.iterdir():
        if item.is_file() and item.suffix.lower() == ".json":
            body_part = get_body_part(item.name)
            if body_part:
                subdir = TEST_CASES_DIR / body_part
                subdir.mkdir(parents=True, exist_ok=True)
                dest = subdir / item.name
                item.rename(dest)
                moved += 1
                print(f"  {item.name} -> {body_part}/")
            else:
                skipped += 1
                print(f"  (skip) {item.name}")

    print(f"\nDone: moved {moved} files, skipped {skipped}.")


if __name__ == "__main__":
    main()

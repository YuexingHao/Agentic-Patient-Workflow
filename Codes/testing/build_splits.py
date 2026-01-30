#!/usr/bin/env python3
"""
Build train / validation / test splits from the test-cases folder.
Uses stratified split by body_part so each split has similar body-part distribution.
Output: Dataset/testing_results/splits.json (list of test_id per split).
Run from project root: python Codes/testing/build_splits.py
"""

import json
import random
from pathlib import Path

# Script lives in Codes/testing/; project root is two levels up
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
TEST_CASES_DIR = PROJECT_ROOT / "test-cases"
RESULTS_DIR = PROJECT_ROOT / "Dataset" / "testing_results"

BODY_PART_FOLDERS = [
    "ANKLE", "CERVICAL", "ELBOW", "HIP", "KNEE",
    "LUMBAR", "PELVIS", "SHOULDER", "THORACIC",
]

DEFAULT_SEED = 42
DEFAULT_TRAIN_RATIO = 0.6
DEFAULT_VAL_RATIO = 0.2
DEFAULT_TEST_RATIO = 0.2


def load_all_test_ids():
    """Return list of (test_id, body_part) from test-cases/ subfolders."""
    items = []
    for body_part in BODY_PART_FOLDERS:
        subdir = TEST_CASES_DIR / body_part
        if not subdir.is_dir():
            continue
        for path in sorted(subdir.glob("*.json")):
            try:
                with open(path, encoding="utf-8") as f:
                    data = json.load(f)
            except (json.JSONDecodeError, OSError):
                continue
            test_id = data.get("test_id") or path.stem
            items.append((test_id, body_part))
    return items


def stratified_split(items, train_ratio, val_ratio, test_ratio, seed):
    """Split (test_id, body_part) list by body_part so ratios are roughly preserved per body part."""
    assert abs(train_ratio + val_ratio + test_ratio - 1.0) < 1e-6
    rng = random.Random(seed)
    by_body = {}
    for test_id, body_part in items:
        by_body.setdefault(body_part, []).append(test_id)

    train_ids = []
    val_ids = []
    test_ids = []

    for body_part, ids in sorted(by_body.items()):
        ids = list(ids)
        rng.shuffle(ids)
        n = len(ids)
        n_train = max(0, int(n * train_ratio))
        n_val = max(0, int(n * val_ratio))
        n_test = n - n_train - n_val
        if n_test < 0:
            n_test = 0
            n_val = n - n_train
        train_ids.extend(ids[:n_train])
        val_ids.extend(ids[n_train : n_train + n_val])
        test_ids.extend(ids[n_train + n_val :])

    rng.shuffle(train_ids)
    rng.shuffle(val_ids)
    rng.shuffle(test_ids)
    return train_ids, val_ids, test_ids


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Build train/validation/test splits from test-cases.")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED, help="Random seed for reproducibility.")
    parser.add_argument("--train", type=float, default=DEFAULT_TRAIN_RATIO, help="Train fraction (default 0.6).")
    parser.add_argument("--val", type=float, default=DEFAULT_VAL_RATIO, help="Validation fraction (default 0.2).")
    parser.add_argument("--test", type=float, default=DEFAULT_TEST_RATIO, help="Test fraction (default 0.2).")
    parser.add_argument("--output-dir", default=None, help="Output directory (default: Dataset/testing_results).")
    args = parser.parse_args()

    total = args.train + args.val + args.test
    if abs(total - 1.0) > 1e-6:
        print("--train, --val, --test must sum to 1.0")
        return
    out_dir = Path(args.output_dir) if args.output_dir else RESULTS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    items = load_all_test_ids()
    if not items:
        print("No test cases found under", TEST_CASES_DIR)
        return

    train_ids, val_ids, test_ids = stratified_split(
        items, args.train, args.val, args.test, args.seed
    )

    splits = {
        "train": train_ids,
        "validation": val_ids,
        "test": test_ids,
        "meta": {
            "seed": args.seed,
            "train_ratio": args.train,
            "val_ratio": args.val,
            "test_ratio": args.test,
            "total_cases": len(items),
            "n_train": len(train_ids),
            "n_validation": len(val_ids),
            "n_test": len(test_ids),
        },
    }

    out_path = out_dir / "splits.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(splits, f, indent=2)
    print(f"Wrote {out_path}")
    print(f"  train: {len(train_ids)}, validation: {len(val_ids)}, test: {len(test_ids)}")


if __name__ == "__main__":
    main()

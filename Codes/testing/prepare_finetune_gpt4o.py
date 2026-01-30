#!/usr/bin/env python3
"""
Prepare OpenAI fine-tuning JSONL from the training (and optionally validation) split.
Uses the same system/user/assistant format as run_test_gpt4o so a fine-tuned model
can be evaluated with run_test_gpt4o.py --model <fine_tuned_model_id>.

Output: Dataset/testing_results/finetune_train.jsonl, optionally finetune_validation.jsonl.
Then upload via OpenAI dashboard or API and create a fine-tuning job.
Run from project root: python Codes/testing/prepare_finetune_gpt4o.py
"""

import json
import sys
from pathlib import Path

# Script lives in Codes/testing/; project root is two levels up
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
TEST_CASES_DIR = PROJECT_ROOT / "test-cases"
RESULTS_DIR = PROJECT_ROOT / "Dataset" / "testing_results"
SPLITS_FILE = RESULTS_DIR / "splits.json"

BODY_PART_FOLDERS = [
    "ANKLE", "CERVICAL", "ELBOW", "HIP", "KNEE",
    "LUMBAR", "PELVIS", "SHOULDER", "THORACIC",
]

SYSTEM_PROMPT = """You are a prior authorization reviewer for imaging requests. Given the procedure and clinical information, output exactly one decision: APPROVE, DENY, REQUEST DATA, or CLARIFICATION.

Reply in this format only (no other text):
Decision: <one of APPROVE, DENY, REQUEST DATA, CLARIFICATION>
Reasoning: <1-3 sentences>
"""


def load_splits(splits_path=None):
    path = Path(splits_path) if splits_path else SPLITS_FILE
    if not path.exists():
        print(f"Splits file not found: {path}")
        print("Run: python Codes/testing/build_splits.py")
        sys.exit(1)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_all_cases():
    cases = {}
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
            cases[test_id] = {
                "body_part": body_part,
                "input": data.get("input") or {},
                "expected_output": data.get("expected_output") or {},
            }
    return cases


def case_to_messages(test_id, case):
    """Build [system, user, assistant] messages for one training example."""
    inp = case["input"]
    out = case["expected_output"]
    procedure = (inp.get("procedure_name") or "").strip() or inp.get("cpt_code", "")
    referral = (inp.get("referral_reason") or "").strip()
    narrative = (inp.get("clinical_narrative") or "").strip()

    user_content = f"""Procedure: {procedure}
Referral reason: {referral}

Clinical narrative:
{narrative}

Output Decision and Reasoning in the required format."""

    decision = out.get("decision", "APPROVE")
    rationale = (out.get("rationale") or "").strip() or "(per policy)"
    assistant_content = f"Decision: {decision}\nReasoning: {rationale}"

    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
        {"role": "assistant", "content": assistant_content},
    ]


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Prepare OpenAI fine-tuning JSONL from train (and optionally val) split.")
    parser.add_argument("--splits", default=str(SPLITS_FILE), help="Path to splits.json.")
    parser.add_argument("--include-validation", action="store_true", help="Also write finetune_validation.jsonl from validation split.")
    parser.add_argument("--output-dir", default=None, help="Output directory (default: Dataset/testing_results).")
    args = parser.parse_args()

    out_dir = Path(args.output_dir) if args.output_dir else RESULTS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    splits = load_splits(args.splits)
    cases = load_all_cases()

    train_ids = splits.get("train", [])
    val_ids = splits.get("validation", [])

    def write_jsonl(ids, filename):
        path = out_dir / filename
        n = 0
        with open(path, "w", encoding="utf-8") as f:
            for test_id in ids:
                if test_id not in cases:
                    continue
                messages = case_to_messages(test_id, cases[test_id])
                f.write(json.dumps({"messages": messages}, ensure_ascii=False) + "\n")
                n += 1
        print(f"Wrote {path} ({n} examples)")
        return n

    n_train = write_jsonl(train_ids, "finetune_train.jsonl")
    if n_train < 10:
        print("Warning: OpenAI fine-tuning requires at least 10 training examples.")

    if args.include_validation and val_ids:
        write_jsonl(val_ids, "finetune_validation.jsonl")

    print("\nNext steps:")
    print("  1. Upload: OpenAI dashboard > Fine-tuning > Create > upload finetune_train.jsonl (purpose: fine-tune)")
    print("  2. Create job: Select base model (e.g. gpt-4o), training file; optionally add finetune_validation.jsonl as validation file")
    print("  3. After job completes, run inference with: python Codes/testing/predict/run_test_gpt4o.py --model ft:gpt-4o:org:xxx")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Prepare Hugging Face fine-tuning JSONL from the training (and optionally validation) split.
Same system/user/assistant message format as run_test_medgemma so the fine-tuned model
can be evaluated with predict/run_test_medgemma.py (load your saved adapter or merged model).

Output: Dataset/testing_results/finetune_medgemma_train.jsonl, optionally finetune_medgemma_validation.jsonl.
Run from project root: python Codes/testing/prepare_finetune_medgemma.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from testing_common import RESULTS_DIR, SPLITS_FILE, SYSTEM_PROMPT, load_splits, load_all_cases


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
    parser = argparse.ArgumentParser(description="Prepare MedGemma fine-tuning JSONL from train (and optionally val) split.")
    parser.add_argument("--splits", default=str(SPLITS_FILE), help="Path to splits.json.")
    parser.add_argument("--include-validation", action="store_true", help="Also write finetune_medgemma_validation.jsonl.")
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

    n_train = write_jsonl(train_ids, "finetune_medgemma_train.jsonl")
    if n_train < 10:
        print("Warning: fine-tuning typically benefits from at least 10 training examples.")
    if args.include_validation and val_ids:
        write_jsonl(val_ids, "finetune_medgemma_validation.jsonl")

    print("\nNext: run_finetune_medgemma.py --dry-run to validate, then run_finetune_medgemma.py (no --dry-run) to train.")


if __name__ == "__main__":
    main()

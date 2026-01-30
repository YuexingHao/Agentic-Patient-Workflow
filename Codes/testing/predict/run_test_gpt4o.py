#!/usr/bin/env python3
"""
Run GPT-4o on validation and test splits from test-cases; write to Dataset/testing_results/GPT-4o/.
Requires: Dataset/testing_results/splits.json (run build_splits.py first), OPENAI_API_KEY.
Run from project root: python Codes/testing/predict/run_test_gpt4o.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from testing_common import (
    RESULTS_DIR,
    SPLITS_FILE,
    SYSTEM_PROMPT,
    load_splits,
    load_all_cases,
    row_from_case,
    parse_decision_reasoning,
    compute_metrics,
)

OUTPUT_SUBFOLDER = "GPT-4o"


def predict_one(row, client, model, dry_run):
    out = dict(row)
    out.setdefault("predicted_decision", "")
    out.setdefault("prediction_reasoning", "")
    out.setdefault("error", "")
    if dry_run:
        out["predicted_decision"] = row.get("decision", "APPROVE")
        out["prediction_reasoning"] = "(dry run)"
        return out
    procedure = row.get("procedure_name", "") or row.get("cpt_code", "")
    referral = row.get("referral_reason", "")
    narrative = (row.get("clinical_narrative") or "")[:12000]
    user_content = f"""Procedure: {procedure}
Referral reason: {referral}

Clinical narrative:
{narrative}

Output Decision and Reasoning in the required format."""
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user_content}],
            temperature=0,
        )
        text = (resp.choices[0].message.content or "").strip()
        decision, reasoning = parse_decision_reasoning(text)
        out["predicted_decision"] = decision
        out["prediction_reasoning"] = reasoning or "(no reasoning provided)"
    except Exception as e:
        out["error"] = str(e)
    return out


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Run GPT-4o on validation and test splits; write to Dataset/testing_results/GPT-4o/.")
    parser.add_argument("--splits", default=str(SPLITS_FILE), help="Path to splits.json.")
    parser.add_argument("--model", default="gpt-4o", help="OpenAI model name.")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--run-train", action="store_true", help="Also run on train split.")
    args = parser.parse_args()

    splits = load_splits(args.splits)
    cases = load_all_cases()
    train_ids = splits.get("train", [])
    val_ids = splits.get("validation", [])
    test_ids = splits.get("test", [])

    def rows_for_ids(ids):
        return [row_from_case(tid, cases[tid]) for tid in ids if tid in cases]
    train_rows = rows_for_ids(train_ids)
    val_rows = rows_for_ids(val_ids)
    test_rows = rows_for_ids(test_ids)

    if not val_rows and not test_rows:
        print("No validation or test cases found.")
        return

    client = None
    if not args.dry_run:
        try:
            from openai import OpenAI
            client = OpenAI()
        except ImportError:
            print("Install: pip install openai. Set OPENAI_API_KEY.")
            sys.exit(1)

    out_dir = RESULTS_DIR / OUTPUT_SUBFOLDER
    out_dir.mkdir(parents=True, exist_ok=True)
    if args.run_train and train_rows:
        print(f"Will run validation ({len(val_rows)}), test ({len(test_rows)}), then train ({len(train_rows)}).")
    else:
        print(f"Will run validation ({len(val_rows)}), test ({len(test_rows)}).")

    def run_split(name, rows):
        if not rows:
            return
        print(f"Running GPT-4o on {name} ({len(rows)} cases)...")
        results = []
        for i, row in enumerate(rows):
            results.append(predict_one(row, client, args.model, args.dry_run))
            if not args.dry_run and (i + 1) % 10 == 0:
                print(f"  {name}: {i + 1}/{len(rows)}")
        pred_path = out_dir / f"predictions_{name}.json"
        with open(pred_path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        print(f"Wrote {pred_path}")
        metrics = compute_metrics(results)
        metrics_path = out_dir / f"metrics_{name}.json"
        with open(metrics_path, "w", encoding="utf-8") as f:
            json.dump(metrics, f, indent=2)
        print(f"Wrote {metrics_path} (accuracy: {metrics.get('accuracy', 0):.4f})")

    run_split("validation", val_rows)
    run_split("test", test_rows)
    if args.run_train and train_rows:
        run_split("train", train_rows)
    print("Done. Results in", out_dir)


if __name__ == "__main__":
    main()

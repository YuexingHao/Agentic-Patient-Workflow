#!/usr/bin/env python3
"""
Use GPT-5 to add prediction columns to a preliminary testing set.
Default input: Dataset/preliminary_testing/preliminary_testing.json.
Writes preliminary_testing_gpt5.json and .csv in Dataset/preliminary_testing/GPT-5/.
Requires: pip install openai, OPENAI_API_KEY in environment.
Run from project root: python Codes/preliminary_testing/predict/predict_decision_gpt5.py
"""

import argparse
import csv
import json
import os
from pathlib import Path

# Script lives in Codes/preliminary_testing/predict/; project root is three levels up
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
DATASET_DIR = PROJECT_ROOT / "Dataset"
PRELIMINARY_TESTING_DIR = DATASET_DIR / "preliminary_testing"
DEFAULT_INPUT = PRELIMINARY_TESTING_DIR / "preliminary_testing.json"

DECISION_OPTIONS = ("APPROVE", "DENY", "REQUEST DATA", "CLARIFICATION")

SYSTEM_PROMPT = """You are a prior authorization reviewer for imaging requests. Given the procedure and clinical information, output exactly one decision: APPROVE, DENY, REQUEST DATA, or CLARIFICATION.

Reply in this format only (no other text):
Decision: <one of APPROVE, DENY, REQUEST DATA, CLARIFICATION>
Reasoning: <1-3 sentences>
"""


def policy_family_for_body_part(body_part: str) -> str:
    """Spine body parts use Spine Imaging; others use MSK Imaging."""
    if (body_part or "").upper() in ("CERVICAL", "THORACIC", "LUMBAR"):
        return "Spine Imaging"
    return "MSK Imaging"


def predict_one(row: dict, client, model: str, dry_run: bool) -> dict:
    """Call GPT-5 for one row; add predicted_decision, prediction_reasoning, prediction_policy, policy_family, error."""
    out = dict(row)
    out.setdefault("error", "")
    out.setdefault("predicted_decision", "")
    out.setdefault("prediction_reasoning", "")
    out.setdefault("prediction_policy", "")
    out.setdefault("policy_family", "")

    if dry_run:
        out["predicted_decision"] = row.get("decision", "APPROVE")
        out["prediction_reasoning"] = "(dry run)"
        out["prediction_policy"] = policy_family_for_body_part(row.get("body_part", ""))
        out["policy_family"] = out["prediction_policy"]
        return out

    procedure = row.get("procedure_name", "") or row.get("cpt_code", "")
    referral = row.get("referral_reason", "")
    narrative = (row.get("clinical_narrative") or "")[:12000]  # cap length

    user_content = f"""Procedure: {procedure}
Referral reason: {referral}

Clinical narrative:
{narrative}

Output Decision and Reasoning in the required format."""

    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_content},
            ],
            temperature=0,
        )
        text = (resp.choices[0].message.content or "").strip()

        # Parse "Decision: X" and "Reasoning: Y"
        decision = ""
        reasoning = ""
        for line in text.split("\n"):
            line = line.strip()
            if line.upper().startswith("DECISION:"):
                decision = line.split(":", 1)[-1].strip().upper()
            elif line.upper().startswith("REASONING:"):
                reasoning = line.split(":", 1)[-1].strip()

        # Normalize decision to one of the allowed values
        if "REQUEST" in decision and "DATA" in decision:
            decision = "REQUEST DATA"
        elif "CLARIFICATION" in decision:
            decision = "CLARIFICATION"
        elif "DENY" in decision:
            decision = "DENY"
        elif "APPROVE" in decision:
            decision = "APPROVE"
        else:
            decision = decision or "APPROVE"

        if decision not in DECISION_OPTIONS:
            decision = "APPROVE"

        out["predicted_decision"] = decision
        out["prediction_reasoning"] = reasoning or "(no reasoning provided)"
        out["prediction_policy"] = policy_family_for_body_part(row.get("body_part", ""))
        out["policy_family"] = out["prediction_policy"]
    except Exception as e:
        out["error"] = str(e)
        out["predicted_decision"] = ""
        out["prediction_reasoning"] = ""

    return out


def main():
    parser = argparse.ArgumentParser(description="Add GPT-5 prediction columns to preliminary testing set.")
    parser.add_argument(
        "--input",
        default=str(DEFAULT_INPUT),
        help="Input JSON path (default: Dataset/preliminary_testing/preliminary_testing.json). Can be filename under that dir or path under Dataset.",
    )
    parser.add_argument("--dry-run", action="store_true", help="Do not call API; set predicted_decision=decision.")
    parser.add_argument("--model", default="gpt-5", help="OpenAI model (default: gpt-5).")
    args = parser.parse_args()

    # Resolve input path
    inp = Path(args.input)
    if not inp.is_absolute():
        if inp.name == inp.as_posix() and (PRELIMINARY_TESTING_DIR / inp).exists():
            inp = PRELIMINARY_TESTING_DIR / inp
        elif (DATASET_DIR / inp).exists():
            inp = DATASET_DIR / inp
        else:
            inp = PROJECT_ROOT / inp
    if not inp.exists():
        print(f"Input file not found: {inp}")
        print("Run build_preliminary_set.py first, or pass --input path/to/preliminary_testing.json")
        return

    # Output to GPT-5 subfolder
    out_dir = PRELIMINARY_TESTING_DIR / "GPT-5"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_json = out_dir / "preliminary_testing_gpt5.json"
    out_csv = out_dir / "preliminary_testing_gpt5.csv"

    with open(inp, encoding="utf-8") as f:
        rows = json.load(f)
    if not rows:
        print("No rows in input.")
        return

    client = None
    if not args.dry_run:
        try:
            from openai import OpenAI
            client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
        except ImportError:
            print("Install openai: pip install openai")
            return
        if not os.environ.get("OPENAI_API_KEY"):
            print("Set OPENAI_API_KEY in the environment.")
            return

    results = []
    for i, row in enumerate(rows):
        results.append(predict_one(row, client, args.model, args.dry_run))
        if not args.dry_run and (i + 1) % 5 == 0:
            print(f"  Processed {i + 1}/{len(rows)}")

    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"Wrote {out_json} ({len(results)} rows)")

    fieldnames = list(results[0].keys()) if results else []
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(results)
    print(f"Wrote {out_csv} ({len(results)} rows)")


if __name__ == "__main__":
    main()

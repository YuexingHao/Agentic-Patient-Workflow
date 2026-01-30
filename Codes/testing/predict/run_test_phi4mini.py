#!/usr/bin/env python3
"""
Run Phi-4-mini-instruct (microsoft/Phi-4-mini-instruct) on validation and test splits; write to Dataset/testing_results/Phi-4-mini/.
Requires: Dataset/testing_results/splits.json (run build_splits.py first), transformers>=4.49.0, torch.
Run from project root: python Codes/testing/predict/run_test_phi4mini.py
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

OUTPUT_SUBFOLDER = "Phi-4-mini"


def predict_one(row, tokenizer, model, max_new_tokens, dry_run):
    import torch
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
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ]
        text = tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True,
        )
        model_inputs = tokenizer(text, return_tensors="pt", truncation=True, max_length=8192)
        device = getattr(model, "device", None) or next(model.parameters()).device
        model_inputs = {k: v.to(device) for k, v in model_inputs.items()}
        with torch.no_grad():
            generated_ids = model.generate(
                **model_inputs,
                max_new_tokens=max_new_tokens,
                do_sample=False,
                pad_token_id=tokenizer.pad_token_id or tokenizer.eos_token_id,
            )
        input_len = model_inputs["input_ids"].shape[1]
        output_ids = generated_ids[0][input_len:]
        response = tokenizer.decode(output_ids, skip_special_tokens=True).strip()
        decision, reasoning = parse_decision_reasoning(response)
        out["predicted_decision"] = decision
        out["prediction_reasoning"] = reasoning or "(no reasoning provided)"
    except Exception as e:
        out["error"] = str(e)
    return out


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Run Phi-4-mini on validation and test splits; write to Dataset/testing_results/Phi-4-mini/.")
    parser.add_argument("--splits", default=str(SPLITS_FILE), help="Path to splits.json.")
    parser.add_argument("--model", default="microsoft/Phi-4-mini-instruct", help="Hugging Face model id.")
    parser.add_argument("--device", default="auto")
    parser.add_argument("--max-new-tokens", type=int, default=512)
    parser.add_argument("--attn-implementation", default=None, choices=["eager", "sdpa", "flash_attention_2"], help="Use 'eager' on V100 or earlier.")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--run-train", action="store_true", help="Also run on train split.")
    args = parser.parse_args()

    splits = load_splits(args.splits)
    cases = load_all_cases()

    def rows_for_ids(ids):
        return [row_from_case(tid, cases[tid]) for tid in ids if tid in cases]
    train_rows = rows_for_ids(splits.get("train", []))
    val_rows = rows_for_ids(splits.get("validation", []))
    test_rows = rows_for_ids(splits.get("test", []))

    if not val_rows and not test_rows:
        print("No validation or test cases found.")
        return

    tokenizer = None
    model = None
    if not args.dry_run:
        try:
            from transformers import AutoModelForCausalLM, AutoTokenizer
            import torch
            print(f"Loading tokenizer and model: {args.model} ...")
            tokenizer = AutoTokenizer.from_pretrained(args.model, trust_remote_code=True)
            load_kw = {
                "torch_dtype": "auto",
                "device_map": args.device if args.device == "auto" else None,
                "trust_remote_code": True,
            }
            if getattr(args, "attn_implementation", None):
                load_kw["attn_implementation"] = args.attn_implementation
            model = AutoModelForCausalLM.from_pretrained(args.model, **load_kw)
            if args.device not in ("auto", "cuda"):
                model = model.to(args.device)
            print("Model loaded.")
        except ImportError as e:
            print("Install: pip install transformers accelerate torch (Phi-4 needs transformers>=4.49.0)")
            raise SystemExit(1) from e

    out_dir = RESULTS_DIR / OUTPUT_SUBFOLDER
    out_dir.mkdir(parents=True, exist_ok=True)
    if args.run_train and train_rows:
        print(f"Will run validation ({len(val_rows)}), test ({len(test_rows)}), then train ({len(train_rows)}).")
    else:
        print(f"Will run validation ({len(val_rows)}), test ({len(test_rows)}).")

    def run_split(name, rows):
        if not rows:
            return
        print(f"Running Phi-4-mini on {name} ({len(rows)} cases)...")
        results = []
        for i, row in enumerate(rows):
            results.append(predict_one(row, tokenizer, model, args.max_new_tokens, args.dry_run))
            if not args.dry_run and (i + 1) % 5 == 0:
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

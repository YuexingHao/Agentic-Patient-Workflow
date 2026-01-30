#!/usr/bin/env python3
"""
Use Hugging Face Qwen 14B to add prediction columns to a preliminary testing set.
Default input: Dataset/preliminary_testing/preliminary_testing.json.
Writes preliminary_testing_qwen14b.json and .csv in Dataset/preliminary_testing/Qwen-14B/.
Requires: pip install transformers accelerate torch; optional: Hugging Face login for gated models.
Run from project root: python Codes/preliminary_testing/predict/predict_decision_qwen14b.py

With RAG (policy context from PageIndex): use --rag to inject retrieved policy guidance into each
prompt. Requires PAGEINDEX_API_KEY and prior run of pageindex_rag.py submit (and status completed).
Use --rag-test to query only the test PDF (fewer credits).

Note: preliminary_testing_qwen14b.json is produced ONLY by this script (it calls the Qwen model).
compare_predictions.py only reads that file and writes metrics; it does not run Qwen or fill
predicted_decision/prediction_reasoning. After fixing bugs, re-run this script to regenerate the file.
"""

import argparse
import csv
import json
import os
import sys
from pathlib import Path

# Script lives in Codes/preliminary_testing/predict/; project root is three levels up
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
DATASET_DIR = PROJECT_ROOT / "Dataset"
PRELIMINARY_TESTING_DIR = DATASET_DIR / "preliminary_testing"
DEFAULT_INPUT = PRELIMINARY_TESTING_DIR / "preliminary_testing.json"
OUTPUT_SUBFOLDER = "Qwen-14B"
OUTPUT_SUFFIX = "qwen14b"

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


def get_rag_context(procedure: str, body_part: str, rag_client, query_rag_return_fn, test_only: bool, cache: dict) -> str:
    """Build a RAG question from procedure/body_part, call PageIndex, return policy text. Uses cache to avoid duplicate queries."""
    key = (procedure or "").strip() or (body_part or "").strip() or "imaging"
    if key in cache:
        return cache[key]
    question = (
        f"What are the prior authorization criteria for {procedure or body_part or 'this imaging study'}? "
        "When is it approved, denied, or when is more information or clarification needed?"
    )
    text = query_rag_return_fn(rag_client, question, test_only=test_only, wait=True, verbose=True)
    cache[key] = text
    return text


def parse_decision_reasoning(text: str) -> tuple:
    """Extract Decision and Reasoning from model output. Returns (decision, reasoning)."""
    decision = ""
    reasoning = ""
    for line in (text or "").strip().split("\n"):
        line = line.strip()
        if line.upper().startswith("DECISION:"):
            decision = line.split(":", 1)[-1].strip().upper()
        elif line.upper().startswith("REASONING:"):
            reasoning = line.split(":", 1)[-1].strip()
    # Normalize decision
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
    return decision, reasoning


def predict_one(
    row: dict,
    tokenizer,
    model,
    model_name: str,
    device: str,
    max_new_tokens: int,
    dry_run: bool,
    rag_context: str = "",
) -> dict:
    """Call Qwen for one row; add predicted_decision, prediction_reasoning, prediction_policy, policy_family, error."""
    import torch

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
    narrative = (row.get("clinical_narrative") or "")[:12000]

    if rag_context:
        user_content = f"""Relevant policy guidance:
{rag_context[:4000]}

Procedure: {procedure}
Referral reason: {referral}

Clinical narrative:
{narrative}

Using the policy guidance above, output Decision and Reasoning in the required format."""
    else:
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
            messages,
            tokenize=False,
            add_generation_prompt=True,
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
        # Decode only the new tokens (model_inputs is a dict: input_ids, attention_mask, etc.)
        input_len = model_inputs["input_ids"].shape[1]
        output_ids = generated_ids[0][input_len:]
        response = tokenizer.decode(output_ids, skip_special_tokens=True).strip()

        decision, reasoning = parse_decision_reasoning(response)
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
    parser = argparse.ArgumentParser(description="Add Qwen 14B prediction columns to preliminary testing set.")
    parser.add_argument(
        "--input",
        default=str(DEFAULT_INPUT),
        help="Input JSON path (default: Dataset/preliminary_testing/preliminary_testing.json).",
    )
    parser.add_argument("--dry-run", action="store_true", help="Do not load model; set predicted_decision=decision.")
    parser.add_argument(
        "--model",
        default="Qwen/Qwen2.5-14B-Instruct",
        help="Hugging Face model id (default: Qwen/Qwen2.5-14B-Instruct).",
    )
    parser.add_argument("--device", default="auto", help="Device for inference: auto, cuda, cpu (default: auto).")
    parser.add_argument("--max-new-tokens", type=int, default=512, help="Max new tokens per response (default: 512).")
    parser.add_argument("--rag", action="store_true", help="Use PageIndex RAG to inject policy guidance into each prompt (requires PAGEINDEX_API_KEY and pageindex_rag submit/status).")
    parser.add_argument("--rag-test", action="store_true", help="With --rag: query only the test PDF (fewer credits).")
    args = parser.parse_args()

    # Resolve input path
    inp = Path(args.input)
    if not inp.is_absolute():
        if inp.name == inp.as_posix() and (PRELIMINARY_TESTING_DIR / inp).exists():
            inp = PRELIMINARY_TESTING_DIR / inp
        elif str(inp).startswith(("Dataset/", "Dataset\\")):
            inp = PROJECT_ROOT / inp
        elif (DATASET_DIR / inp).exists():
            inp = DATASET_DIR / inp
        else:
            inp = PROJECT_ROOT / inp
    if not inp.exists():
        print(f"Input file not found: {inp}")
        print("Run build_preliminary_set.py first, or pass --input path/to/preliminary_testing.json")
        return

    out_dir = PRELIMINARY_TESTING_DIR / OUTPUT_SUBFOLDER
    out_dir.mkdir(parents=True, exist_ok=True)
    out_json = out_dir / f"preliminary_testing_{OUTPUT_SUFFIX}.json"
    out_csv = out_dir / f"preliminary_testing_{OUTPUT_SUFFIX}.csv"

    with open(inp, encoding="utf-8") as f:
        rows = json.load(f)
    if not rows:
        print("No rows in input.")
        return

    rag_client = None
    query_rag_return_fn = None
    rag_cache = {}
    if getattr(args, "rag", False) and not args.dry_run:
        try:
            sys.path.insert(0, str(PROJECT_ROOT / "Codes" / "rag_pageindex"))
            from pageindex_rag import get_client, query_rag_return
            rag_client = get_client()
            query_rag_return_fn = query_rag_return
            print("RAG enabled: policy context will be injected from PageIndex.")
        except Exception as e:
            print(f"RAG disabled (could not load pageindex_rag): {e}")
            print("Run without --rag, or set PAGEINDEX_API_KEY and ensure pageindex_rag.py submit/status completed.")

    tokenizer = None
    model = None
    if not args.dry_run:
        try:
            from transformers import AutoModelForCausalLM, AutoTokenizer
            import torch
            print(f"Loading tokenizer and model: {args.model} ...")
            tokenizer = AutoTokenizer.from_pretrained(args.model, trust_remote_code=True)
            model = AutoModelForCausalLM.from_pretrained(
                args.model,
                torch_dtype="auto",
                device_map=args.device if args.device == "auto" else None,
                trust_remote_code=True,
            )
            if args.device != "auto" and args.device != "cuda":
                model = model.to(args.device)
            print("Model loaded.")
        except ImportError as e:
            print("Install: pip install transformers accelerate torch")
            raise SystemExit(1) from e

    results = []
    for i, row in enumerate(rows):
        rag_ctx = ""
        if rag_client and query_rag_return_fn:
            procedure = row.get("procedure_name", "") or row.get("cpt_code", "")
            body_part = row.get("body_part", "")
            rag_ctx = get_rag_context(procedure, body_part, rag_client, query_rag_return_fn, getattr(args, "rag_test", False), rag_cache)
        results.append(predict_one(row, tokenizer, model, args.model, args.device, args.max_new_tokens, args.dry_run, rag_context=rag_ctx))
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

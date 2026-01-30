#!/usr/bin/env python3
"""
Fine-tune MedGemma 4B (google/medgemma-4b-it) on the train split using LoRA/SFT.
Uses Dataset/testing_results/finetune_medgemma_train.jsonl (and optional validation).
With --dry-run: only validate splits and data; no model load, no training.

Run from project root:
  python Codes/testing/run_finetune_medgemma.py --dry-run
  python Codes/testing/run_finetune_medgemma.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from testing_common import (
    RESULTS_DIR,
    SPLITS_FILE,
    load_splits,
    load_all_cases,
)

TRAIN_JSONL = Path(RESULTS_DIR) / "finetune_medgemma_train.jsonl"
VAL_JSONL = Path(RESULTS_DIR) / "finetune_medgemma_validation.jsonl"
DEFAULT_OUTPUT_DIR = Path(RESULTS_DIR) / "medgemma_finetuned"


def dry_run(splits_path, data_dir):
    """Validate splits and fine-tuning data; print counts and one example. No model load."""
    print("=== Dry run: validating train/validation/test splits and fine-tuning data ===\n")

    # Load splits
    path = Path(splits_path) if splits_path else SPLITS_FILE
    if not path.exists():
        print(f"Splits file not found: {path}")
        print("Run: python Codes/testing/build_splits.py")
        return 1
    with open(path, encoding="utf-8") as f:
        splits = json.load(f)
    train_ids = splits.get("train", [])
    val_ids = splits.get("validation", [])
    test_ids = splits.get("test", [])
    meta = splits.get("meta", {})
    print(f"Splits: train={len(train_ids)}, validation={len(val_ids)}, test={len(test_ids)}")
    if meta:
        print(f"  (seed={meta.get('seed')}, ratios train/val/test = {meta.get('train_ratio')}/{meta.get('val_ratio')}/{meta.get('test_ratio')})")
    print()

    # Load all cases to ensure we have data for each split
    cases = load_all_cases()
    train_in_cases = sum(1 for tid in train_ids if tid in cases)
    val_in_cases = sum(1 for tid in val_ids if tid in cases)
    test_in_cases = sum(1 for tid in test_ids if tid in cases)
    print(f"Cases found in test-cases/: train={train_in_cases}, validation={val_in_cases}, test={test_in_cases}")
    if train_in_cases < len(train_ids):
        print(f"  Warning: {len(train_ids) - train_in_cases} train IDs not found in test-cases/")
    print()

    # Fine-tuning JSONL
    data_dir = Path(data_dir) if data_dir else RESULTS_DIR
    train_jsonl = data_dir / "finetune_medgemma_train.jsonl"
    val_jsonl = data_dir / "finetune_medgemma_validation.jsonl"
    if train_jsonl.exists():
        n_train = 0
        with open(train_jsonl, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    n_train += 1
        print(f"Fine-tuning train file: {train_jsonl} ({n_train} examples)")
        # Show first example
        with open(train_jsonl, encoding="utf-8") as f:
            first = f.readline()
        if first.strip():
            ex = json.loads(first)
            msgs = ex.get("messages", [])
            print(f"  First example: {len(msgs)} messages (roles: {[m.get('role') for m in msgs]})")
            for i, m in enumerate(msgs):
                content = (m.get("content") or "")[:80]
                print(f"    [{i}] {m.get('role')}: {content}...")
    else:
        print(f"Fine-tuning train file not found: {train_jsonl}")
        print("  Run: python Codes/testing/prepare_finetune_medgemma.py [--include-validation]")
    if val_jsonl.exists():
        n_val = sum(1 for _ in open(val_jsonl, encoding="utf-8") if _.strip())
        print(f"Fine-tuning validation file: {val_jsonl} ({n_val} examples)")
    else:
        print(f"No validation JSONL: {val_jsonl} (optional; use prepare_finetune_medgemma.py --include-validation)")
    print("\nDry run done. To actually fine-tune, run without --dry-run (and install trl, peft, datasets).")
    return 0


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Fine-tune MedGemma 4B on train split (LoRA/SFT).")
    parser.add_argument("--dry-run", action="store_true", help="Only validate splits and data; no model, no training.")
    parser.add_argument("--splits", default=str(SPLITS_FILE), help="Path to splits.json.")
    parser.add_argument("--data-dir", default=str(RESULTS_DIR), help="Directory containing finetune_medgemma_*.jsonl.")
    parser.add_argument("--model", default="google/medgemma-4b-it", help="Base model id.")
    parser.add_argument("--output-dir", default=str(DEFAULT_OUTPUT_DIR), help="Where to save adapter/checkpoints.")
    parser.add_argument("--train-file", default=None, help="Override path to train JSONL.")
    parser.add_argument("--val-file", default=None, help="Override path to validation JSONL.")
    parser.add_argument("--max-steps", type=int, default=100, help="Training max steps (default 100).")
    parser.add_argument("--batch-size", type=int, default=2, help="Per-device train batch size.")
    parser.add_argument("--lr", type=float, default=2e-5, help="Learning rate.")
    args = parser.parse_args()

    if args.dry_run:
        return dry_run(args.splits, args.data_dir)

    # Real fine-tuning: require TRL, PEFT, datasets
    train_path = Path(args.train_file) if args.train_file else Path(args.data_dir) / "finetune_medgemma_train.jsonl"
    if not train_path.exists():
        print(f"Train file not found: {train_path}")
        print("Run: python Codes/testing/prepare_finetune_medgemma.py")
        return 1

    try:
        from datasets import load_dataset
        from transformers import AutoModelForCausalLM, AutoTokenizer
        from trl import SFTConfig, SFTTrainer
        from peft import LoraConfig, get_peft_model
    except ImportError as e:
        print("Install: pip install trl peft datasets transformers accelerate")
        raise SystemExit(1) from e

    print("Loading dataset...")
    dataset = load_dataset("json", data_files=str(train_path), split="train")
    val_path = Path(args.val_file) if args.val_file else Path(args.data_dir) / "finetune_medgemma_validation.jsonl"
    eval_dataset = None
    if val_path.exists():
        eval_dataset = load_dataset("json", data_files=str(val_path), split="train")

    print(f"Loading tokenizer and model: {args.model} ...")
    tokenizer = AutoTokenizer.from_pretrained(args.model, trust_remote_code=True)
    model = AutoModelForCausalLM.from_pretrained(
        args.model,
        torch_dtype="auto",
        device_map="auto",
        trust_remote_code=True,
    )
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    lora_config = LoraConfig(
        r=8,
        lora_alpha=16,
        target_modules=["q_proj", "v_proj", "k_proj", "o_proj"],
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
    )
    model = get_peft_model(model, lora_config)

    # SFTConfig holds both training args and SFT-specific options (dataset_text_field, max_length)
    sft_config = SFTConfig(
        output_dir=args.output_dir,
        max_steps=args.max_steps,
        per_device_train_batch_size=args.batch_size,
        learning_rate=args.lr,
        logging_steps=10,
        save_steps=50,
        save_total_limit=2,
        bf16=True,
        remove_unused_columns=False,
        dataset_text_field="text",
        max_length=2048,
    )

    def format_example(example):
        messages = example.get("messages", [])
        text = tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=False,
        )
        return {"text": text}

    dataset = dataset.map(format_example, remove_columns=dataset.column_names)
    if eval_dataset is not None:
        eval_dataset = eval_dataset.map(format_example, remove_columns=eval_dataset.column_names)

    trainer = SFTTrainer(
        model=model,
        args=sft_config,
        train_dataset=dataset,
        eval_dataset=eval_dataset,
        processing_class=tokenizer,
    )
    print("Starting training...")
    trainer.train()
    trainer.save_model(args.output_dir)
    tokenizer.save_pretrained(args.output_dir)
    print(f"Saved adapter and tokenizer to {args.output_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main() or 0)

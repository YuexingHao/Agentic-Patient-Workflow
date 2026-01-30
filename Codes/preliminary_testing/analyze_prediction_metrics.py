#!/usr/bin/env python3
"""
Data analysis over all prediction_metrics*.json in the preliminary testing folder(s).
Finds all prediction_metrics*.json in Dataset/preliminary_testing,
loads each, and produces comparison reports.
Run from project root: python Codes/preliminary_testing/analyze_prediction_metrics.py
"""

import csv
import json
import shutil
from pathlib import Path
from collections import defaultdict

# Script lives in Codes/preliminary_testing/; project root is two levels up
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DATASET_DIR = PROJECT_ROOT / "Dataset"

# Folder to scan for prediction_metrics*.json and write reports
OUTPUT_DIR = DATASET_DIR / "preliminary_testing"
# Subfolders that contain model-specific metrics (also get a copy of analysis reports)
MODEL_SUBFOLDERS = ["GPT-4o", "GPT-5", "Qwen-14B", "MedGemma-4B", "Phi-4-mini"]


def find_metrics_files():
    """Return list of (model_name, path) for each prediction_metrics*.json found (top level + subfolders)."""
    found = []
    seen_models = set()
    if not OUTPUT_DIR.exists():
        return found
    for p in OUTPUT_DIR.glob("**/prediction_metrics*.json"):
            # model name: prediction_metrics_gpt4o.json -> gpt4o; prediction_metrics.json -> baseline
            stem = p.stem  # prediction_metrics_gpt4o or prediction_metrics
            if stem == "prediction_metrics":
                model = "baseline"
            else:
                model = stem.replace("prediction_metrics_", "", 1)
            if model not in seen_models:
                seen_models.add(model)
                found.append((model, p))
    return sorted(found, key=lambda x: (x[0].lower(), str(x[1])))


def load_metrics(path):
    """Load a prediction_metrics JSON; return dict or None if invalid."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict) and "accuracy" in data:
            return data
    except (json.JSONDecodeError, OSError):
        pass
    return None


def run_analysis():
    """Load all metrics files, build comparison, write reports."""
    files = find_metrics_files()
    if not files:
        print(f"No prediction_metrics*.json found under {OUTPUT_DIR}")
        print("Run compare_predictions.py first to generate metrics.")
        return

    # Load all
    models = {}
    for model, path in files:
        data = load_metrics(path)
        if data is None:
            print(f"Skip (invalid): {path}")
            continue
        models[model] = {"path": str(path), **data}
        print(f"Loaded: {model} <- {path.name}")

    if not models:
        print("No valid metrics loaded.")
        return

    # --- Summary comparison ---
    summary_rows = []
    for model, data in models.items():
        summary_rows.append({
            "model": model,
            "accuracy": data.get("accuracy"),
            "total": data.get("total"),
            "correct": data.get("correct"),
            "macro_precision": data.get("macro_avg", {}).get("precision"),
            "macro_recall": data.get("macro_avg", {}).get("recall"),
            "macro_f1": data.get("macro_avg", {}).get("f1"),
            "weighted_precision": data.get("weighted_avg", {}).get("precision"),
            "weighted_recall": data.get("weighted_avg", {}).get("recall"),
            "weighted_f1": data.get("weighted_avg", {}).get("f1"),
            "n_misclassified": len(data.get("misclassified", [])),
        })
    summary_rows.sort(key=lambda r: (r["accuracy"] or 0), reverse=True)

    # --- Per-class comparison ---
    all_classes = set()
    for data in models.values():
        all_classes.update(data.get("per_class", {}).keys())
    all_classes = sorted(all_classes)

    per_class_rows = []
    for model, data in models.items():
        pc = data.get("per_class", {})
        for cls in all_classes:
            c = pc.get(cls, {})
            per_class_rows.append({
                "model": model,
                "class": cls,
                "precision": c.get("precision"),
                "recall": c.get("recall"),
                "f1": c.get("f1"),
                "support": c.get("support"),
            })

    # --- By body part (if present) ---
    by_body_summary = []
    body_parts = set()
    for data in models.values():
        bbp = data.get("by_body_part") or {}
        body_parts.update(bbp.keys())
    body_parts = sorted(body_parts)

    for model, data in models.items():
        bbp = data.get("by_body_part") or {}
        for bp in body_parts:
            m = bbp.get(bp, {})
            by_body_summary.append({
                "model": model,
                "body_part": bp,
                "accuracy": m.get("accuracy"),
                "total": m.get("total"),
                "correct": m.get("correct"),
                "n_misclassified": len(m.get("misclassified", [])),
            })

    # --- Misclassification patterns (decision -> predicted_decision counts per model) ---
    misclass_patterns = defaultdict(lambda: defaultdict(int))
    for model, data in models.items():
        for m in data.get("misclassified", []):
            true_l = m.get("decision", "")
            pred_l = m.get("predicted_decision", "")
            if true_l or pred_l:
                misclass_patterns[model][f"{true_l} -> {pred_l}"] += 1

    # --- Build report dict ---
    report = {
        "models": list(models.keys()),
        "summary": summary_rows,
        "per_class": per_class_rows,
        "by_body_part": by_body_summary if by_body_summary else None,
        "misclassification_patterns": {
            m: dict(counts) for m, counts in misclass_patterns.items()
        },
        "files_loaded": {m: models[m]["path"] for m in models},
    }

    # --- Write outputs ---
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_json = OUTPUT_DIR / "analysis_report.json"
    out_csv_summary = OUTPUT_DIR / "analysis_summary.csv"
    out_txt = OUTPUT_DIR / "analysis_report.txt"

    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(f"Wrote {out_json}")

    if summary_rows:
        with open(out_csv_summary, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=summary_rows[0].keys())
            writer.writeheader()
            writer.writerows(summary_rows)
        print(f"Wrote {out_csv_summary}")

    # Human-readable report
    lines = [
        "PRELIMINARY TESTING – METRICS ANALYSIS",
        "=" * 50,
        "",
        "Models loaded: " + ", ".join(models.keys()),
        "",
        "SUMMARY (by accuracy, descending)",
        "-" * 40,
    ]
    for r in summary_rows:
        acc = r.get("accuracy")
        total = r.get("total")
        correct = r.get("correct")
        n_miss = r.get("n_misclassified")
        lines.append(f"  {r['model']}: accuracy={acc} ({correct}/{total}), misclassified={n_miss}")
        lines.append(f"    macro   P={r.get('macro_precision')} R={r.get('macro_recall')} F1={r.get('macro_f1')}")
        lines.append(f"    weighted P={r.get('weighted_precision')} R={r.get('weighted_recall')} F1={r.get('weighted_f1')}")
    lines.append("")
    lines.append("MISCLASSIFICATION PATTERNS (decision -> predicted)")
    lines.append("-" * 40)
    for model in report["models"]:
        patterns = report["misclassification_patterns"].get(model, {})
        lines.append(f"  {model}:")
        for pattern, count in sorted(patterns.items(), key=lambda x: -x[1]):
            lines.append(f"    {pattern}: {count}")
        if not patterns:
            lines.append("    (none)")
    lines.append("")
    if by_body_summary:
        lines.append("BY BODY PART (accuracy per model)")
        lines.append("-" * 40)
        for model in report["models"]:
            subset = [r for r in by_body_summary if r["model"] == model]
            for r in subset:
                if r.get("total") is not None and r.get("accuracy") is not None:
                    lines.append(f"  {model} / {r['body_part']}: {r['accuracy']} ({r['correct']}/{r['total']}), misclassified={r['n_misclassified']}")
    with open(out_txt, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"Wrote {out_txt}")

    # Copy analysis reports into each model subfolder
    report_files = [out_json.name, out_txt.name]
    if summary_rows:
        report_files.append(out_csv_summary.name)
    for sub in MODEL_SUBFOLDERS:
        subdir = OUTPUT_DIR / sub
        if subdir.is_dir():
            for name in report_files:
                src = OUTPUT_DIR / name
                if src.exists():
                    shutil.copy2(src, subdir / name)
            print(f"Copied analysis reports to {subdir}")


def main():
    run_analysis()


if __name__ == "__main__":
    main()

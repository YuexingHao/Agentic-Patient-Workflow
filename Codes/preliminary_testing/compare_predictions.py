#!/usr/bin/env python3
"""
Compare decision vs predicted_decision in preliminary_testing_<model>.json.
Writes prediction_metrics_<model>.json and prediction_metrics_<model>.txt.
Run from project root: python Codes/preliminary_testing/compare_predictions.py [--model gpt4o|gpt5|...]
"""

import argparse
import json
from pathlib import Path
from collections import defaultdict

# Script lives in Codes/preliminary_testing/; project root is two levels up
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DATASET_DIR = PROJECT_ROOT / "Dataset"
OUTPUT_DIR = DATASET_DIR / "preliminary_testing"
DEFAULT_MODEL = "gpt4o"
# Model suffix -> subfolder under preliminary_testing
MODEL_TO_SUBFOLDER = {"gpt4o": "GPT-4o", "gpt5": "GPT-5", "qwen14b": "Qwen-14B", "medgemma4b": "MedGemma-4B", "phi4mini": "Phi-4-mini"}


def round4(x):
    """Round to 4 decimal places for JSON; keep ints as ints."""
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        return round(x, 4) if abs(x - round(x)) > 1e-9 else round(x)
    return x


def metrics_for(y_true, y_pred, labels):
    """Compute accuracy, per_class, macro_avg, weighted_avg, confusion_matrix, misclassified rows."""
    from sklearn.metrics import (
        accuracy_score,
        precision_recall_fscore_support,
        confusion_matrix,
    )

    n = len(y_true)
    if n == 0:
        return {
            "accuracy": 0.0,
            "total": 0,
            "correct": 0,
            "per_class": {},
            "macro_avg": {"precision": 0.0, "recall": 0.0, "f1": 0.0},
            "weighted_avg": {"precision": 0.0, "recall": 0.0, "f1": 0.0},
            "confusion_matrix": {},
            "misclassified": [],
        }

    # Labels: union of unique true and pred, then sort for stable order
    all_labels = sorted(set(y_true) | set(y_pred))
    if labels is not None:
        all_labels = sorted(set(all_labels) | set(labels))
    label_to_idx = {l: i for i, l in enumerate(all_labels)}

    acc = accuracy_score(y_true, y_pred)
    precision, recall, f1, support = precision_recall_fscore_support(
        y_true, y_pred, labels=all_labels, zero_division=0
    )
    cm = confusion_matrix(y_true, y_pred, labels=all_labels)

    per_class = {}
    for i, label in enumerate(all_labels):
        per_class[label] = {
            "precision": round4(precision[i]),
            "recall": round4(recall[i]),
            "f1": round4(f1[i]),
            "support": int(support[i]),
        }

    n_classes = len(all_labels)
    macro_p = sum(precision) / n_classes if n_classes else 0
    macro_r = sum(recall) / n_classes if n_classes else 0
    macro_f1 = sum(f1) / n_classes if n_classes else 0
    total_support = sum(support)
    w_p = sum(p * s for p, s in zip(precision, support)) / total_support if total_support else 0
    w_r = sum(r * s for r, s in zip(recall, support)) / total_support if total_support else 0
    w_f1 = sum(f * s for f, s in zip(f1, support)) / total_support if total_support else 0

    macro_avg = {
        "precision": round4(macro_p),
        "recall": round4(macro_r),
        "f1": round4(macro_f1),
    }
    weighted_avg = {
        "precision": round4(w_p),
        "recall": round4(w_r),
        "f1": round4(w_f1),
    }

    # confusion_matrix: actual -> { predicted -> count }
    cm_dict = {}
    for i, actual in enumerate(all_labels):
        cm_dict[actual] = {}
        for j, pred in enumerate(all_labels):
            if cm[i, j] > 0:
                cm_dict[actual][pred] = int(cm[i, j])

    correct = sum(1 for t, p in zip(y_true, y_pred) if t == p)
    misclassified = []  # filled by caller with row info

    return {
        "accuracy": round4(acc),
        "total": n,
        "correct": correct,
        "per_class": per_class,
        "macro_avg": macro_avg,
        "weighted_avg": weighted_avg,
        "confusion_matrix": cm_dict,
        "misclassified": misclassified,
    }


def main():
    parser = argparse.ArgumentParser(description="Compare decision vs predicted_decision; write prediction_metrics_<model>.json/.txt.")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"Model suffix for input/output filenames (default: {DEFAULT_MODEL}).")
    args = parser.parse_args()
    model = args.model.strip() or DEFAULT_MODEL
    subfolder = MODEL_TO_SUBFOLDER.get(model, model)
    model_dir = OUTPUT_DIR / subfolder

    inp = model_dir / f"preliminary_testing_{model}.json"
    if not inp.exists():
        print(f"Input not found: {inp}")
        print(f"Run Codes/preliminary_testing/predict/predict_decision_{model}.py first to generate it in {model_dir}")
        return

    with open(inp, encoding="utf-8") as f:
        rows = json.load(f)

    if not rows:
        print("No rows in input.")
        return

    y_true = []
    y_pred = []
    rows_with_info = []
    for r in rows:
        true_val = (r.get("decision") or "").strip()
        pred_val = (r.get("predicted_decision") or "").strip()
        y_true.append(true_val)
        y_pred.append(pred_val)
        rows_with_info.append((true_val, pred_val, r))

    all_labels = sorted(set(y_true) | set(y_pred))
    overall = metrics_for(y_true, y_pred, all_labels)

    # Misclassified: rows where decision != predicted_decision
    overall["misclassified"] = [
        {
            "body_part": r.get("body_part", ""),
            "file": r.get("file", ""),
            "decision": true_val,
            "predicted_decision": pred_val,
            "match": False,
        }
        for true_val, pred_val, r in rows_with_info
        if true_val != pred_val
    ]

    # By body part
    by_body = defaultdict(list)
    for (true_val, pred_val, r) in rows_with_info:
        by_body[r.get("body_part", "")].append((true_val, pred_val, r))

    by_body_part = {}
    for body_part in sorted(by_body.keys()):
        group = by_body[body_part]
        y_t = [x[0] for x in group]
        y_p = [x[1] for x in group]
        labels_bp = sorted(set(y_t) | set(y_p))
        m = metrics_for(y_t, y_p, labels_bp)
        m["classes"] = labels_bp
        m["misclassified"] = [
            {
                "body_part": r.get("body_part", ""),
                "file": r.get("file", ""),
                "decision": t,
                "predicted_decision": p,
                "match": False,
            }
            for t, p, r in group
            if t != p
        ]
        by_body_part[body_part] = m

    report = {
        "accuracy": overall["accuracy"],
        "total": overall["total"],
        "correct": overall["correct"],
        "per_class": overall["per_class"],
        "macro_avg": overall["macro_avg"],
        "weighted_avg": overall["weighted_avg"],
        "confusion_matrix": overall["confusion_matrix"],
        "misclassified": overall["misclassified"],
        "by_body_part": by_body_part,
    }

    model_dir.mkdir(parents=True, exist_ok=True)
    out_json = model_dir / f"prediction_metrics_{model}.json"
    out_txt = model_dir / f"prediction_metrics_{model}.txt"

    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    # Human-readable summary
    lines = [
        f"Accuracy: {report['accuracy']} ({report['correct']}/{report['total']})",
        "",
        "Per-class:",
    ]
    for label, pc in report["per_class"].items():
        lines.append(f"  {label}: P={pc['precision']} R={pc['recall']} F1={pc['f1']} support={pc['support']}")
    lines.extend(["", "Macro avg: " + str(report["macro_avg"]), "Weighted avg: " + str(report["weighted_avg"])])
    lines.append("")
    lines.append("Misclassified:")
    for m in report["misclassified"]:
        lines.append(f"  {m['file']}: {m['decision']} -> {m['predicted_decision']}")
    with open(out_txt, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"Wrote {out_json}")
    print(f"Wrote {out_txt}")


if __name__ == "__main__":
    main()

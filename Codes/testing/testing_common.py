#!/usr/bin/env python3
"""
Shared helpers for Codes/testing: load splits, load test cases, row format, parse decision, compute metrics.
Used by predict/run_test_*.py scripts.
"""

import json
import sys
from pathlib import Path

# Script lives in Codes/testing/; project root is parent of Codes (three levels up from file)
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
TEST_CASES_DIR = PROJECT_ROOT / "test-cases"
RESULTS_DIR = PROJECT_ROOT / "Dataset" / "testing_results"
SPLITS_FILE = RESULTS_DIR / "splits.json"

BODY_PART_FOLDERS = [
    "ANKLE", "CERVICAL", "ELBOW", "HIP", "KNEE",
    "LUMBAR", "PELVIS", "SHOULDER", "THORACIC",
]

DECISION_OPTIONS = ("APPROVE", "DENY", "REQUEST DATA", "CLARIFICATION")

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


def row_from_case(test_id, case):
    inp = case["input"]
    out = case["expected_output"]
    return {
        "test_id": test_id,
        "body_part": case["body_part"],
        "procedure_name": (inp.get("procedure_name") or "").strip(),
        "cpt_code": inp.get("cpt_code", ""),
        "referral_reason": (inp.get("referral_reason") or "").strip(),
        "clinical_narrative": (inp.get("clinical_narrative") or "").strip(),
        "decision": out.get("decision", ""),
    }


def parse_decision_reasoning(text):
    decision = ""
    reasoning = ""
    for line in (text or "").strip().split("\n"):
        line = line.strip()
        if line.upper().startswith("DECISION:"):
            decision = line.split(":", 1)[-1].strip().upper()
        elif line.upper().startswith("REASONING:"):
            reasoning = line.split(":", 1)[-1].strip()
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


def compute_metrics(rows, decision_key="decision", pred_key="predicted_decision"):
    try:
        from sklearn.metrics import (
            accuracy_score,
            precision_recall_fscore_support,
            confusion_matrix,
        )
    except ImportError:
        return {"error": "sklearn not installed", "accuracy": 0, "total": len(rows)}

    def round4(x):
        if isinstance(x, (int, float)) and not isinstance(x, bool):
            return round(x, 4) if abs(x - round(x)) > 1e-9 else round(x)
        return x

    y_true = [r[decision_key] for r in rows]
    y_pred = [r[pred_key] for r in rows]
    n = len(y_true)
    if n == 0:
        return {
            "accuracy": 0.0, "total": 0, "correct": 0, "per_class": {},
            "macro_avg": {"precision": 0.0, "recall": 0.0, "f1": 0.0},
            "weighted_avg": {"precision": 0.0, "recall": 0.0, "f1": 0.0},
            "confusion_matrix": {}, "misclassified_test_ids": [],
        }

    all_labels = sorted(set(y_true) | set(y_pred) | set(DECISION_OPTIONS))
    acc = accuracy_score(y_true, y_pred)
    precision, recall, f1, support = precision_recall_fscore_support(
        y_true, y_pred, labels=all_labels, zero_division=0
    )
    cm = confusion_matrix(y_true, y_pred, labels=all_labels)
    n_classes = len(all_labels)
    total_support = sum(support)
    cm_dict = {}
    for i, actual in enumerate(all_labels):
        cm_dict[actual] = {pred: int(cm[i, j]) for j, pred in enumerate(all_labels) if cm[i, j] > 0}
    correct = sum(1 for t, p in zip(y_true, y_pred) if t == p)
    misclassified = [rows[i].get("test_id", i) for i, (t, p) in enumerate(zip(y_true, y_pred)) if t != p]

    return {
        "accuracy": round4(acc),
        "total": n,
        "correct": correct,
        "per_class": {
            label: {"precision": round4(precision[i]), "recall": round4(recall[i]), "f1": round4(f1[i]), "support": int(support[i])}
            for i, label in enumerate(all_labels)
        },
        "macro_avg": {
            "precision": round4(sum(precision) / n_classes if n_classes else 0),
            "recall": round4(sum(recall) / n_classes if n_classes else 0),
            "f1": round4(sum(f1) / n_classes if n_classes else 0),
        },
        "weighted_avg": {
            "precision": round4(sum(p * s for p, s in zip(precision, support)) / total_support if total_support else 0),
            "recall": round4(sum(r * s for r, s in zip(recall, support)) / total_support if total_support else 0),
            "f1": round4(sum(f * s for f, s in zip(f1, support)) / total_support if total_support else 0),
        },
        "confusion_matrix": cm_dict,
        "misclassified_test_ids": misclassified,
    }

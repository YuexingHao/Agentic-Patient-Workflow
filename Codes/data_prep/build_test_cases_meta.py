#!/usr/bin/env python3
"""
Build a meta-file (CSV + JSON) that consolidates all test-case JSONs into one table for analysis.
Run from project root: python Codes/data_prep/build_test_cases_meta.py
"""

import csv
import json
from pathlib import Path

# Script lives in Codes/data_prep/; project root is two levels up
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
TEST_CASES_DIR = PROJECT_ROOT / "test-cases"
DATASET_DIR = PROJECT_ROOT / "Dataset"
RAW_DATA_DIR = DATASET_DIR / "raw_data_analysis"
META_CSV = RAW_DATA_DIR / "test-cases-meta.csv"
META_JSON = RAW_DATA_DIR / "test-cases-meta.json"

# Subfolders to scan (body-part categories)
BODY_PART_FOLDERS = [
    "ANKLE", "CERVICAL", "ELBOW", "HIP", "KNEE",
    "LUMBAR", "PELVIS", "SHOULDER", "THORACIC",
]

# Truncate long text in table for readability (full text kept in JSON)
MAX_CELL_CHARS = 200


def truncate(s: str, max_len: int = MAX_CELL_CHARS) -> str:
    if not s or not isinstance(s, str):
        return ""
    s = s.replace("\n", " ").strip()
    return s[:max_len] + ("..." if len(s) > max_len else "")


def load_all_cases():
    rows = []
    for body_part in BODY_PART_FOLDERS:
        subdir = TEST_CASES_DIR / body_part
        if not subdir.is_dir():
            continue
        for path in sorted(subdir.glob("*.json")):
            try:
                with open(path, encoding="utf-8") as f:
                    data = json.load(f)
            except (json.JSONDecodeError, OSError) as e:
                rows.append({
                    "body_part": body_part,
                    "file": path.name,
                    "error": str(e),
                    **{k: "" for k in (
                        "test_id", "test_name", "description", "decision",
                        "cpt_code", "procedure_name", "diagnosis_codes",
                        "referral_reason", "criteria_met", "criteria_not_met",
                        "rationale", "clinical_narrative", "patient_guid",
                        "request_id", "associated_referrals",
                        "policy_group_id", "policy_group_name", "policy_id",
                    )}
                })
                continue

            inp = data.get("input") or {}
            out = data.get("expected_output") or {}
            policy = out.get("policy_reference") or {}

            diagnosis_codes = inp.get("diagnosis_codes") or []
            diag_str = "; ".join(diagnosis_codes) if isinstance(diagnosis_codes, list) else str(diagnosis_codes)
            associated_referrals = inp.get("associated_referrals") or []
            assoc_ref_str = "; ".join(str(x).strip() for x in associated_referrals if x) if isinstance(associated_referrals, list) else str(associated_referrals)
            criteria_met = out.get("criteria_met") or []
            criteria_met_str = "; ".join(criteria_met) if isinstance(criteria_met, list) else str(criteria_met)
            criteria_not_met = out.get("criteria_not_met") or []
            criteria_not_met_str = "; ".join(criteria_not_met) if isinstance(criteria_not_met, list) else str(criteria_not_met)

            rows.append({
                "body_part": body_part,
                "file": path.name,
                "test_id": data.get("test_id", ""),
                "test_name": (data.get("test_name") or "").strip(),
                "description": (data.get("description") or "").strip(),
                "decision": out.get("decision", ""),
                "cpt_code": inp.get("cpt_code", ""),
                "procedure_name": (inp.get("procedure_name") or "").strip(),
                "diagnosis_codes": diag_str,
                "referral_reason": (inp.get("referral_reason") or "").strip(),
                "request_id": (inp.get("request_id") or "").strip(),
                "associated_referrals": assoc_ref_str,
                "criteria_met": criteria_met_str,
                "criteria_not_met": criteria_not_met_str,
                "rationale": (out.get("rationale") or "").strip(),
                "clinical_narrative": (inp.get("clinical_narrative") or "").strip(),
                "patient_guid": inp.get("patient_guid", ""),
                "policy_group_id": policy.get("group_id", ""),
                "policy_group_name": policy.get("group_name", ""),
                "policy_id": policy.get("polic_id", ""),
                "error": "",
            })

    return rows


def build_table_for_csv(rows):
    """Flatten for CSV: truncate long fields for readability."""
    return [
        {
            **{k: (truncate(v) if k in ("rationale", "clinical_narrative", "description", "associated_referrals") and v else v)
               for k, v in row.items()},
        }
        for row in rows
    ]


def main():
    if not TEST_CASES_DIR.is_dir():
        print(f"Test cases directory not found: {TEST_CASES_DIR}")
        return

    rows = load_all_cases()
    if not rows:
        print("No test cases found.")
        return

    fieldnames = [
        "body_part", "file", "test_id", "test_name", "description",
        "decision", "cpt_code", "procedure_name", "diagnosis_codes",
        "referral_reason", "request_id", "associated_referrals",
        "criteria_met", "criteria_not_met",
        "rationale", "clinical_narrative", "patient_guid",
        "policy_group_id", "policy_group_name", "policy_id", "error",
    ]

    # CSV (truncated long text for spreadsheet use)
    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
    table_csv = build_table_for_csv(rows)
    with open(META_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(table_csv)
    print(f"Wrote {META_CSV} ({len(rows)} rows)")

    # JSON (full content for programmatic analysis)
    with open(META_JSON, "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=2, ensure_ascii=False)
    print(f"Wrote {META_JSON} ({len(rows)} rows)")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Streamlined PHI (Protected Health Information) detector for healthcare datasets.

Scans files for critical PHI patterns:
- Social Security Numbers (SSN)
- Medical Record Numbers (MRN) 
- Patient IDs
- Credit Card Numbers

Usage:
    python scripts/phi_detector.py data/symptom-data/raw/*.json
    python scripts/phi_detector.py api/main.py training/train.py
"""

import re
import sys
from pathlib import Path
from typing import List, Tuple


class PHIDetector:
    """Detector for Protected Health Information patterns."""

    def __init__(self):
        # Critical PHI patterns (focused on healthcare data)
        self.phi_patterns = {
            # Social Security Numbers
            "ssn": r"\b\d{3}-\d{2}-\d{4}\b",
            # Medical record numbers
            "mrn": r"\b(?:MRN|mrn)[:\s]*\d+\b",
            # Patient IDs
            "patient_id": r"\b(?:patient|pt)[:\s]*(?:id|number)?[:\s]*\d+\b",
            # Credit card numbers (financial PII)
            "credit_card": r"\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b",
        }

        # Files to exclude from scanning
        self.exclude_patterns = [
            r"\.git/",
            r"\.dvc/",
            r"__pycache__/",
            r"venv/",
            r"\.env",
            r"\.secrets\.baseline",
            r"\.gitignore",
            r"README\.md",
            r"CLAUDE\.md",
            r"\.yaml$",
            r"\.yml$",
        ]

    def should_scan_file(self, file_path: str) -> bool:
        """Check if file should be scanned for PHI."""
        for pattern in self.exclude_patterns:
            if re.search(pattern, file_path):
                return False
        return True

    def scan_file(self, file_path: str) -> List[Tuple[str, int, str]]:
        """Scan a single file for PHI patterns."""
        findings = []

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
                lines = content.split("\n")

                for line_num, line in enumerate(lines, 1):
                    for pattern_name, pattern in self.phi_patterns.items():
                        matches = re.finditer(pattern, line, re.IGNORECASE)
                        for match in matches:
                            findings.append((pattern_name, line_num, match.group()))
        except Exception as e:
            print(f"Error scanning {file_path}: {e}", file=sys.stderr)

        return findings

    def scan_files(self, file_paths: List[str]) -> bool:
        """Scan multiple files for PHI patterns."""
        total_findings = 0

        for file_path in file_paths:
            if not self.should_scan_file(file_path):
                continue

            phi_findings = self.scan_file(file_path)

            if phi_findings:
                print(f"\n⚠️  Potential PHI found in {file_path}:")
                for pattern_name, line_number, matched_text in phi_findings:
                    print(f"  Line {line_number}: {pattern_name} - {matched_text}")
                total_findings += len(phi_findings)

        if total_findings > 0:
            print(f"\n❌ Total PHI findings: {total_findings}")
            print("Please review these findings and ensure no real PHI is committed.")
            return False

        print("✅ No PHI patterns detected in scanned files.")
        return True


def main():
    """Main entry point for PHI detection."""
    if len(sys.argv) < 2:
        print("Usage: python scripts/phi_detector.py <file1> [file2] ...")
        print("Example: python scripts/phi_detector.py data/symptom-data/raw/*.json")
        sys.exit(1)

    phi_detector = PHIDetector()
    file_paths = sys.argv[1:]

    print(f"🔍 Scanning {len(file_paths)} files for PHI patterns...")
    scan_success = phi_detector.scan_files(file_paths)

    if not scan_success:
        sys.exit(1)


if __name__ == "__main__":
    main()

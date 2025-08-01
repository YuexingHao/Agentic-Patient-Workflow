#!/usr/bin/env python3
"""
PHI (Protected Health Information) detection script for pre-commit hooks.

This script scans files for potential PHI patterns and flags them for review.
"""

import re
import sys
from pathlib import Path
from typing import List, Set, Tuple


class PHIDetector:
    """Detector for Protected Health Information patterns."""

    def __init__(self):
        # Common PHI patterns
        self.phi_patterns = {
            # Social Security Numbers
            'ssn': r'\b\d{3}-\d{2}-\d{4}\b',
            
            # Phone numbers
            'phone': r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',
            
            # Email addresses
            'email': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            
            # Dates (MM/DD/YYYY or YYYY-MM-DD)
            'date': r'\b\d{1,2}/\d{1,2}/\d{4}\b|\b\d{4}-\d{2}-\d{2}\b',
            
            # Medical record numbers
            'mrn': r'\bMRN[:\s]*\d+\b',
            
            # Patient IDs
            'patient_id': r'\b(?:patient|pt)[:\s]*(?:id|number)?[:\s]*\d+\b',
            
            # Names (basic pattern - could be improved)
            'name': r'\b(?:Mr\.|Mrs\.|Ms\.|Dr\.)\s+[A-Z][a-z]+\s+[A-Z][a-z]+\b',
            
            # Addresses (basic pattern)
            'address': r'\b\d+\s+[A-Za-z\s]+(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd)\b',
            
            # Credit card numbers
            'credit_card': r'\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b',
            
            # IP addresses
            'ip_address': r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b',
        }
        
        # Files to exclude from scanning
        self.exclude_patterns = [
            r'\.git/',
            r'\.dvc/',
            r'__pycache__/',
            r'\.venv/',
            r'venv/',
            r'node_modules/',
            r'\.env',
            r'\.secrets\.baseline',
            r'\.gitignore',
            r'README\.md',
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
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                lines = content.split('\n')
                
                for line_num, line in enumerate(lines, 1):
                    for pattern_name, pattern in self.phi_patterns.items():
                        matches = re.finditer(pattern, line, re.IGNORECASE)
                        for match in matches:
                            findings.append((
                                pattern_name,
                                line_num,
                                match.group()
                            ))
        except Exception as e:
            print(f"Error scanning {file_path}: {e}", file=sys.stderr)
        
        return findings

    def scan_files(self, file_paths: List[str]) -> bool:
        """Scan multiple files for PHI patterns."""
        total_findings = 0
        
        for file_path in file_paths:
            if not self.should_scan_file(file_path):
                continue
                
            findings = self.scan_file(file_path)
            
            if findings:
                print(f"\nPotential PHI found in {file_path}:")
                for pattern_name, line_num, match in findings:
                    print(f"  Line {line_num}: {pattern_name} - {match}")
                total_findings += len(findings)
        
        if total_findings > 0:
            print(f"\nTotal PHI findings: {total_findings}")
            print("Please review these findings and ensure no real PHI is committed.")
            return False
        
        return True


def main():
    """Main entry point for PHI detection."""
    if len(sys.argv) < 2:
        print("Usage: python phi_detector.py <file1> [file2] ...")
        sys.exit(1)
    
    detector = PHIDetector()
    file_paths = sys.argv[1:]
    
    success = detector.scan_files(file_paths)
    
    if not success:
        sys.exit(1)


if __name__ == "__main__":
    main() 
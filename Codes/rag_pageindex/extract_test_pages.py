#!/usr/bin/env python3
"""
Extract the first N pages from the Cigna Musculoskeletal Imaging Guidelines PDF
to a small test file for PageIndex, to avoid using too much credit on the full document.

Run from project root:
  python Codes/rag_pageindex/extract_test_pages.py
  python Codes/rag_pageindex/extract_test_pages.py --pages 10
"""

import argparse
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
POLICIES_DIR = PROJECT_ROOT / "policies"
MSK_FULL_PDF = POLICIES_DIR / "Cigna_Musculoskeletal Imaging Guidelines_V2.0.2025_Eff05.15.2025_pub03.28.2025upd05.23.2025.pdf"
TEST_PDF_NAME = "test_msk_first_pages.pdf"  # written to policies/


def main():
    parser = argparse.ArgumentParser(description="Extract first N pages of MSK guideline for PageIndex test")
    parser.add_argument("--pages", type=int, default=5, help="Number of pages to extract (default: 5)")
    args = parser.parse_args()

    if not MSK_FULL_PDF.is_file():
        print(f"Policy file not found: {MSK_FULL_PDF}")
        return

    try:
        from pypdf import PdfReader, PdfWriter
    except ImportError:
        print("Install pypdf: pip install pypdf")
        return

    reader = PdfReader(str(MSK_FULL_PDF))
    total = len(reader.pages)
    n = min(args.pages, total)
    if n < 1:
        print("PDF has no pages.")
        return

    writer = PdfWriter()
    for i in range(n):
        writer.add_page(reader.pages[i])

    out_path = POLICIES_DIR / TEST_PDF_NAME
    with open(out_path, "wb") as f:
        writer.write(f)

    print(f"Extracted first {n} pages to {out_path} (full PDF has {total} pages)")
    print("Then run: python Codes/rag_pageindex/pageindex_rag.py submit --test")


if __name__ == "__main__":
    main()

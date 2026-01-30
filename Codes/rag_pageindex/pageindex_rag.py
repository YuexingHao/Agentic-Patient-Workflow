#!/usr/bin/env python3
"""
RAG over the two policy PDFs in policies/ using PageIndex.
See: https://docs.pageindex.ai/quickstart

1. Submit the Cigna Musculoskeletal and Spine Imaging guidelines to PageIndex.
2. Save doc_ids to policies/pageindex_doc_ids.json (so we don't re-submit every time).
3. Query both documents with natural language (RAG).

Requires: pip install pageindex and PAGEINDEX_API_KEY in the environment.
Get an API key: https://dash.pageindex.ai/

Run from project root:
  python Codes/rag_pageindex/pageindex_rag.py submit          # submit PDFs, save doc_ids
  python Codes/rag_pageindex/pageindex_rag.py status           # check processing status
  python Codes/rag_pageindex/pageindex_rag.py query "When is MRI ankle indicated?"
  python Codes/rag_pageindex/pageindex_rag.py query "Compare cervical and lumbar spine MRI criteria"
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path

# Script lives in Codes/rag_pageindex/; project root is two levels up
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
POLICIES_DIR = PROJECT_ROOT / "policies"
DOC_IDS_JSON = POLICIES_DIR / "pageindex_doc_ids.json"

# Policy PDFs (under policies/)
POLICY_PDFS = [
    "Cigna_Musculoskeletal Imaging Guidelines_V2.0.2025_Eff05.15.2025_pub03.28.2025upd05.23.2025.pdf",
    "Cigna_Spine Imaging Guidelines_V1.1.2025_Eff02.14.2025_pub11.27.2024.pdf",
]
# Small test PDF (first N pages of MSK) to save credits; create with extract_test_pages.py
TEST_PDF_NAME = "test_msk_first_pages.pdf"

POLL_INTERVAL_SEC = 10
MAX_POLL_WAIT_SEC = 600  # 10 min


def get_client():
    api_key = os.environ.get("PAGEINDEX_API_KEY")
    if not api_key:
        print("Set PAGEINDEX_API_KEY in the environment. Get a key at https://dash.pageindex.ai/")
        sys.exit(1)
    try:
        from pageindex import PageIndexClient
        return PageIndexClient(api_key=api_key)
    except ImportError:
        print("Install the PageIndex SDK: pip install pageindex")
        sys.exit(1)


def load_doc_ids():
    if not DOC_IDS_JSON.is_file():
        return {}
    with open(DOC_IDS_JSON, encoding="utf-8") as f:
        return json.load(f)


def save_doc_ids(doc_ids: dict):
    POLICIES_DIR.mkdir(parents=True, exist_ok=True)
    with open(DOC_IDS_JSON, "w", encoding="utf-8") as f:
        json.dump(doc_ids, f, indent=2)
    print(f"Saved doc_ids to {DOC_IDS_JSON}")


def cmd_submit(client, test_only: bool = False):
    """Submit policy PDFs to PageIndex and save doc_ids. If test_only, submit only the small test PDF."""
    doc_ids = load_doc_ids()
    if test_only:
        path = POLICIES_DIR / TEST_PDF_NAME
        if not path.is_file():
            print(f"Test PDF not found: {path}")
            print("Run first: python Codes/rag_pageindex/extract_test_pages.py")
            return
        names = [TEST_PDF_NAME]
    else:
        names = POLICY_PDFS
    for name in names:
        path = POLICIES_DIR / name
        if not path.is_file():
            print(f"Policy file not found: {path}")
            continue
        if name in doc_ids and doc_ids.get(name):
            print(f"Already submitted: {name} -> {doc_ids[name]}")
            continue
        print(f"Submitting: {name}")
        result = client.submit_document(str(path))
        doc_id = result.get("doc_id")
        if doc_id:
            doc_ids[name] = doc_id
            print(f"  doc_id: {doc_id}")
        else:
            print(f"  Unexpected response: {result}")
    save_doc_ids(doc_ids)
    print("Run 'python Codes/rag_pageindex/pageindex_rag.py status' to check when processing is done.")


def cmd_status(client):
    """Check processing status of all stored doc_ids."""
    doc_ids = load_doc_ids()
    if not doc_ids:
        print("No doc_ids found. Run 'submit' first.")
        return
    all_ready = True
    for name, doc_id in doc_ids.items():
        info = client.get_document(doc_id)
        status = info.get("status", "?")
        pages = info.get("pageNum", "?")
        print(f"  {name}")
        print(f"    doc_id: {doc_id}  status: {status}  pages: {pages}")
        if status != "completed":
            all_ready = False
    if all_ready:
        print("All documents ready for RAG queries.")
    else:
        print("Wait for status 'completed', then run query.")


def wait_until_ready(client):
    """Poll until all doc_ids have status 'completed' or timeout."""
    doc_ids = load_doc_ids()
    if not doc_ids:
        return False
    ids_list = list(doc_ids.values())
    start = time.time()
    while time.time() - start < MAX_POLL_WAIT_SEC:
        ready = True
        for doc_id in ids_list:
            info = client.get_document(doc_id)
            if info.get("status") != "completed":
                ready = False
                break
        if ready:
            return True
        time.sleep(POLL_INTERVAL_SEC)
        print(".", end="", flush=True)
    print(" Timeout waiting for processing.")
    return False


def cmd_query(client, question: str, wait: bool = True, test_only: bool = False):
    """Run a RAG query over policy document(s). If test_only, use only the test PDF doc_id."""
    doc_ids = load_doc_ids()
    if test_only:
        ids_list = [doc_ids.get(TEST_PDF_NAME)] if doc_ids.get(TEST_PDF_NAME) else []
        if not ids_list:
            print("No test doc_id found. Run 'submit --test' first.")
            return
    else:
        ids_list = [v for v in doc_ids.values() if v]
    if not ids_list:
        print("No doc_ids found. Run 'submit' first, then 'status' until completed.")
        return
    if wait and not wait_until_ready(client):
        return
    # Re-verify status and print so user sees we're querying ready docs
    for name, doc_id in doc_ids.items():
        if doc_id not in ids_list:
            continue
        info = client.get_document(doc_id)
        status = info.get("status", "?")
        print(f"Using doc: {name} (doc_id={doc_id}, status={status})")
    print(f"Query: {question}")
    print()
    # API accepts single doc_id (string) or list; pass string when only one doc to avoid backend issues
    doc_id_arg = ids_list[0] if len(ids_list) == 1 else ids_list
    response = client.chat_completions(
        messages=[{"role": "user", "content": question}],
        doc_id=doc_id_arg,
    )
    content = response.get("choices", [{}])[0].get("message", {}).get("content", "")
    print(content)


def query_rag_return(client, question: str, test_only: bool = False, wait: bool = True, verbose: bool = False) -> str:
    """
    Run a RAG query over policy document(s) and return the response text.
    Use this from other scripts (e.g. predict_decision_qwen14b.py) to inject policy context.
    Returns empty string if doc_ids missing, not ready, or on API error.
    """
    doc_ids = load_doc_ids()
    if test_only:
        ids_list = [doc_ids.get(TEST_PDF_NAME)] if doc_ids.get(TEST_PDF_NAME) else []
    else:
        ids_list = [v for v in doc_ids.values() if v]
    if not ids_list:
        return ""
    if wait and not wait_until_ready(client):
        return ""
    doc_id_arg = ids_list[0] if len(ids_list) == 1 else ids_list
    try:
        response = client.chat_completions(
            messages=[{"role": "user", "content": question}],
            doc_id=doc_id_arg,
        )
        content = response.get("choices", [{}])[0].get("message", {}).get("content", "")
        return (content or "").strip()
    except Exception as e:
        if verbose:
            print(f"RAG query error: {e}", file=sys.stderr)
        return ""


def main():
    parser = argparse.ArgumentParser(description="PageIndex RAG over policies/ PDFs")
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("submit", help="Submit policy PDFs to PageIndex and save doc_ids")
    s.add_argument("--test", action="store_true", help="Submit only the small test PDF (first N pages of MSK) to save credits")
    sub.add_parser("status", help="Check processing status of submitted documents")
    q = sub.add_parser("query", help="Ask a question over policy document(s) (RAG)")
    q.add_argument("question", nargs="+", help="Question (words joined into one string)")
    q.add_argument("--no-wait", action="store_true", help="Do not wait for processing; fail if not ready")
    q.add_argument("--test", action="store_true", help="Query only the test PDF (first N pages of MSK)")
    args = parser.parse_args()

    client = get_client()

    if args.command == "submit":
        cmd_submit(client, test_only=getattr(args, "test", False))
    elif args.command == "status":
        cmd_status(client)
    elif args.command == "query":
        question = " ".join(args.question)
        cmd_query(client, question, wait=not getattr(args, "no_wait", False), test_only=getattr(args, "test", False))


if __name__ == "__main__":
    main()

# rag_pageindex

RAG over the two policy PDFs in **`policies/`** using [PageIndex](https://docs.pageindex.ai/quickstart).

## Scripts

- **pageindex_rag.py** – Submit policy PDFs to PageIndex, then query with natural language.
- **extract_test_pages.py** – Extract the first N pages of the MSK guideline to a small test PDF to save PageIndex credits.

## Test with a few pages (save credits)

```bash
# 1. Extract first 5 pages of the Musculoskeletal guideline (default; use --pages 10 for more)
python Codes/rag_pageindex/extract_test_pages.py
# or: python Codes/rag_pageindex/extract_test_pages.py --pages 10

# 2. Submit only the test PDF to PageIndex
export PAGEINDEX_API_KEY=your_key_here
python Codes/rag_pageindex/pageindex_rag.py submit --test

# 3. Check status, then query the test document
python Codes/rag_pageindex/pageindex_rag.py status
python Codes/rag_pageindex/pageindex_rag.py query "When is MRI ankle indicated?" --test
```

## Full documents

```bash
python Codes/rag_pageindex/pageindex_rag.py submit
python Codes/rag_pageindex/pageindex_rag.py status
python Codes/rag_pageindex/pageindex_rag.py query "When is MRI ankle indicated?"
```

See **Codes/README.md** for full usage.

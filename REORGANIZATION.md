# Reorganization: Clean Names and Layout

This project has been reorganized so that **Python files and folders use consistent, clean names** (lowercase with underscores).

## New structure

| Purpose | Location | Main scripts |
|--------|----------|--------------|
| Data preparation | `Codes/data_prep/` | `categorize_test_cases.py`, `build_test_cases_meta.py`, `build_preliminary_set.py` |
| Preliminary testing | `Codes/preliminary_testing/` | `predict_decision_gpt4o.py`, `compare_predictions.py` |
| PageIndex RAG | `Codes/rag_pageindex/` | `pageindex_rag.py`, `extract_test_pages.py` |

Dataset outputs use **`Dataset/preliminary_testing/`** (lowercase) and filenames like **`preliminary_testing.json`**, **`preliminary_testing_gpt4o.json`**.

---

## Manual steps to finish reorganization

Run these from the **project root** so paths match.

1. **Rename code folders** (lowercase with underscores):

   ```bash
   mv Codes/Preliminary_Testing Codes/preliminary_testing
   mv Codes/RAG_PageIndex Codes/rag_pageindex_old   # keep old name to avoid overwrite; delete after confirming
   ```

   If you already have **`Codes/rag_pageindex/`** (created with the new scripts), you can remove the old folder instead:

   ```bash
   mv Codes/Preliminary_Testing Codes/preliminary_testing
   rm -rf Codes/RAG_PageIndex
   ```

2. **Use the new RAG script name**  
   The RAG entry script is now **`pageindex_rag.py`** (clean name). It lives in **`Codes/rag_pageindex/`**. If you kept **`RAG_PageIndex`**, either rename that folder to **`rag_pageindex`** and rename **`policies_rag_pageindex.py`** to **`pageindex_rag.py`**, or use the new **`Codes/rag_pageindex/`** folder and delete **`RAG_PageIndex`**.

3. **Rename Dataset folder** (so scripts find outputs in `Dataset/preliminary_testing/`):

   ```bash
   mv Dataset/Preliminary_Testing Dataset/preliminary_testing
   ```

   If you had **`preliminary Testing.json`** (with a space), the new pipeline uses **`preliminary_testing.json`**. Run **`python Codes/data_prep/build_preliminary_set.py`** to generate it.

4. **Remove duplicate or obsolete scripts** (optional):

   - **`Codes/build_preliminary_set.py`** and **`Codes/build_test_cases_meta.py`** – same logic now lives in **`Codes/data_prep/`**. You can delete the two files in **`Codes/`** root.
   - Inside **`Codes/preliminary_testing/`**, remove **`build_preliminary_set.py`** and **`categorize_test_cases.py`** if present (they belong in **`data_prep/`**).

---

## Quick reference after reorganization

- **Data prep:**  
  `python Codes/data_prep/categorize_test_cases.py`  
  `python Codes/data_prep/build_test_cases_meta.py`  
  `python Codes/data_prep/build_preliminary_set.py`

- **Preliminary testing:**  
  `python Codes/preliminary_testing/predict_decision_gpt4o.py`  
  `python Codes/preliminary_testing/compare_predictions.py`

- **RAG (PageIndex):**  
  `python Codes/rag_pageindex/extract_test_pages.py`  
  `python Codes/rag_pageindex/pageindex_rag.py submit`  
  `python Codes/rag_pageindex/pageindex_rag.py status`  
  `python Codes/rag_pageindex/pageindex_rag.py query "Your question"`

- **Data paths:**  
  Input/output for preliminary testing: **`Dataset/preliminary_testing/`**  
  Meta table: **`Dataset/raw_data_analysis/test-cases-meta.json`**, **`Dataset/raw_data_analysis/test-cases-meta.csv`**

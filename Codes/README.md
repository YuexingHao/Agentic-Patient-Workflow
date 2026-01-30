# Codes

Scripts for organizing and working with the project. All paths use **lowercase_with_underscores** for folders and clean Python filenames.

## Layout

- **data_prep/** – Categorize test cases, build meta table, build preliminary set
- **preliminary_testing/** – GPT-4o (and other models) predictions and comparison metrics on the preliminary set
- **testing/** – Train/validation/test splits from test-cases; run GPT-4o (and later other models) on val/test; results in **`Dataset/testing_results`**
- **rag_pageindex/** – PageIndex RAG over policy PDFs

---

## data_prep/

### categorize_test_cases.py

Categorizes JSON test-case files under `test-cases/` into subfolders by body part (ANKLE, CERVICAL, ELBOW, HIP, KNEE, LUMBAR, PELVIS, SHOULDER, THORACIC). Files are moved based on the pattern `MRI-{BODY_PART}-{OUTCOME}-{N}.json`.

**Usage** (from project root):

```bash
python Codes/data_prep/categorize_test_cases.py
```

---

### build_test_cases_meta.py

Builds a **meta-file** that puts all test-case JSONs into one table for analysis.

**Output:** `Dataset/raw_data_analysis/test-cases-meta.csv`, `Dataset/raw_data_analysis/test-cases-meta.json` (one row per test case; JSON has full text, CSV truncates long fields).

**Usage:**

```bash
python Codes/data_prep/build_test_cases_meta.py
```

---

### build_preliminary_set.py

Reads **`Dataset/raw_data_analysis/test-cases-meta.json`**, randomly selects **2 rows per unique `body_part`**, and writes:

- **`Dataset/preliminary_testing/preliminary_testing.json`**
- **`Dataset/preliminary_testing/preliminary_testing.csv`**

Uses a fixed random seed. Run after updating the meta file.

**Usage:**

```bash
python Codes/data_prep/build_preliminary_set.py
```

---

## preliminary_testing/

- **predict/** – GPT-4o, GPT-5, Qwen 14B, MedGemma 4B, and Phi-4-mini prediction scripts
- **compare_predictions.py** – compare decision vs predicted_decision, write metrics into model subfolders
- **analyze_prediction_metrics.py** – aggregate analysis over all metrics files; writes reports to top level and copies into **GPT-4o**, **GPT-5**, **Qwen-14B**, **MedGemma-4B**, and **Phi-4-mini** subfolders

**Dataset layout:** **`Dataset/preliminary_testing/`** holds shared **`preliminary_testing.json`** (and **`.csv`**) plus model subfolders **`GPT-4o/`**, **`GPT-5/`**, **`Qwen-14B/`**, **`MedGemma-4B/`**, **`Phi-4-mini/`**. Each subfolder contains that model’s **`preliminary_testing_<model>.json`**, **`prediction_metrics_<model>.json`**, **`.txt`**, and a copy of **`analysis_report.json`**, **`analysis_report.txt`**, **`analysis_summary.csv`**.

### predict/predict_decision_gpt4o.py

Uses **GPT-4o** to add prediction columns. Default input: **`Dataset/preliminary_testing/preliminary_testing.json`**. Writes **`preliminary_testing_gpt4o.json`** and **`.csv`** in **`Dataset/preliminary_testing/GPT-4o/`**.

**Requirements:** `pip install openai`, **`OPENAI_API_KEY`** in the environment.

**Usage:**

```bash
export OPENAI_API_KEY=your_key_here
python Codes/preliminary_testing/predict/predict_decision_gpt4o.py
python Codes/preliminary_testing/predict/predict_decision_gpt4o.py --input preliminary_testing.json
python Codes/preliminary_testing/predict/predict_decision_gpt4o.py --input raw_data_analysis/test-cases-meta.json
python Codes/preliminary_testing/predict/predict_decision_gpt4o.py --dry-run
```

---

### predict/predict_decision_gpt5.py

Uses **GPT-5** to add prediction columns. Default input: **`Dataset/preliminary_testing/preliminary_testing.json`**. Writes **`preliminary_testing_gpt5.json`** and **`.csv`** in **`Dataset/preliminary_testing/GPT-5/`**.

**Requirements:** `pip install openai`, **`OPENAI_API_KEY`** in the environment.

**Usage:**

```bash
export OPENAI_API_KEY=your_key_here
python Codes/preliminary_testing/predict/predict_decision_gpt5.py
python Codes/preliminary_testing/predict/predict_decision_gpt5.py --input preliminary_testing.json
python Codes/preliminary_testing/predict/predict_decision_gpt5.py --dry-run
python Codes/preliminary_testing/predict/predict_decision_gpt5.py --model gpt-5-turbo  # override model
```

---

### predict/predict_decision_qwen14b.py

Uses **Hugging Face Qwen 14B** (e.g. Qwen2.5-14B-Instruct) to add prediction columns. Default input: **`Dataset/preliminary_testing/preliminary_testing.json`**. Writes **`preliminary_testing_qwen14b.json`** and **`.csv`** in **`Dataset/preliminary_testing/Qwen-14B/`**.

**Requirements:** `pip install transformers accelerate torch`. Optional: `huggingface-cli login` for gated models.

**Usage:**

```bash
python Codes/preliminary_testing/predict/predict_decision_qwen14b.py
python Codes/preliminary_testing/predict/predict_decision_qwen14b.py --dry-run
python Codes/preliminary_testing/predict/predict_decision_qwen14b.py --model Qwen/Qwen2-14B-Instruct  # override model
python Codes/preliminary_testing/predict/predict_decision_qwen14b.py --device cpu  # CPU-only
python Codes/preliminary_testing/predict/predict_decision_qwen14b.py --rag       # inject PageIndex RAG policy context (requires PAGEINDEX_API_KEY; run pageindex_rag submit/status first)
python Codes/preliminary_testing/predict/predict_decision_qwen14b.py --rag --rag-test  # RAG using only test PDF (fewer credits)
```

**RAG integration:** Use **`--rag`** to connect with **`pageindex_rag.py`**: for each test case the script queries PageIndex with a policy question (e.g. prior auth criteria for the procedure), then injects the retrieved policy text into the Qwen prompt. This can improve predicted outcomes by grounding decisions in the actual guidelines. Requires **`PAGEINDEX_API_KEY`** and prior **`pageindex_rag.py submit`** (and **`status`** completed). Use **`--rag-test`** to query only the test PDF to save credits.

Then run **`compare_predictions.py --model qwen14b`** and **`analyze_prediction_metrics.py`** to get metrics and analysis in **Qwen-14B/**.

---

### predict/predict_decision_medgemma.py

Uses **Hugging Face MedGemma 4B** (google/medgemma-4b-it) to add prediction columns. Default input: **`Dataset/preliminary_testing/preliminary_testing.json`**. Writes **`preliminary_testing_medgemma4b.json`** and **`.csv`** in **`Dataset/preliminary_testing/MedGemma-4B/`**.

**Requirements:** `pip install transformers accelerate torch`. MedGemma may require Hugging Face login and acceptance of Health AI Developer Foundation terms.

**Usage:**

```bash
python Codes/preliminary_testing/predict/predict_decision_medgemma.py
python Codes/preliminary_testing/predict/predict_decision_medgemma.py --dry-run
python Codes/preliminary_testing/predict/predict_decision_medgemma.py --device cpu
python Codes/preliminary_testing/predict/predict_decision_medgemma.py --rag       # inject PageIndex RAG policy context
python Codes/preliminary_testing/predict/predict_decision_medgemma.py --rag --rag-test
```

Then run **`compare_predictions.py --model medgemma4b`** and **`analyze_prediction_metrics.py`** to get metrics and analysis in **MedGemma-4B/**.

---

### predict/predict_decision_phi4mini.py

Uses **Hugging Face Phi-4-mini-instruct** ([microsoft/Phi-4-mini-instruct](https://huggingface.co/microsoft/Phi-4-mini-instruct)) to add prediction columns. Default input: **`Dataset/preliminary_testing/preliminary_testing.json`**. Writes **`preliminary_testing_phi4mini.json`** and **`.csv`** in **`Dataset/preliminary_testing/Phi-4-mini/`**.

**Requirements:** `pip install transformers accelerate torch` (Phi-4 needs **transformers>=4.49.0**). By default the model uses flash attention (A100/H100 etc.); use **`--attn-implementation eager`** on V100 or earlier GPUs if needed.

**Usage:**

```bash
python Codes/preliminary_testing/predict/predict_decision_phi4mini.py
python Codes/preliminary_testing/predict/predict_decision_phi4mini.py --dry-run
python Codes/preliminary_testing/predict/predict_decision_phi4mini.py --device cpu
python Codes/preliminary_testing/predict/predict_decision_phi4mini.py --attn-implementation eager  # V100 or earlier
python Codes/preliminary_testing/predict/predict_decision_phi4mini.py --rag       # inject PageIndex RAG policy context
python Codes/preliminary_testing/predict/predict_decision_phi4mini.py --rag --rag-test
```

Then run **`compare_predictions.py --model phi4mini`** and **`analyze_prediction_metrics.py`** to get metrics and analysis in **Phi-4-mini/**.

---

### compare_predictions.py

Compares **`decision`** vs **`predicted_decision`** in **`preliminary_testing_<model>.json`**. Reads/writes in model subfolders: **`GPT-4o/`** (gpt4o), **`GPT-5/`** (gpt5), **`Qwen-14B/`** (qwen14b), **`MedGemma-4B/`** (medgemma4b), **`Phi-4-mini/`** (phi4mini).

**Usage:**

```bash
python Codes/preliminary_testing/compare_predictions.py                  # default: gpt4o
python Codes/preliminary_testing/compare_predictions.py --model gpt5     # GPT-5
python Codes/preliminary_testing/compare_predictions.py --model qwen14b   # Qwen 14B
python Codes/preliminary_testing/compare_predictions.py --model medgemma4b  # MedGemma 4B
python Codes/preliminary_testing/compare_predictions.py --model phi4mini    # Phi-4-mini
```

---

### analyze_prediction_metrics.py

Data analysis over all **`prediction_metrics*.json`** under **`Dataset/preliminary_testing`** (top level and **GPT-4o/**, **GPT-5/**, **Qwen-14B/**, **MedGemma-4B/**, **Phi-4-mini/**). Loads each file, compares models, and writes:

**Note:** Run **`compare_predictions.py --model <model>`** for each model (gpt4o, gpt5, qwen14b, medgemma4b, phi4mini) first so that **`prediction_metrics_<model>.json`** exists in each subfolder; otherwise that model will not appear in the analysis.

- **`analysis_report.json`**, **`analysis_report.txt`**, **`analysis_summary.csv`** at top level and copied into **GPT-4o/**, **GPT-5/**, **Qwen-14B/**, **MedGemma-4B/**, and **Phi-4-mini/**.

**Usage:**

```bash
python Codes/preliminary_testing/analyze_prediction_metrics.py
```

---

## testing/

Run the **test-cases** folder through **train / validation / test** splits; evaluate with **GPT-4o**, **GPT-5**, **MedGemma**, **Qwen-14B**, **Phi-4-mini**. Results go to **`Dataset/testing_results`**. Same layout as **preliminary_testing**: **`predict/`** subfolder with one script per model. See **`Codes/testing/README.md`** for full details.

### build_splits.py

Builds train/validation/test splits from **`test-cases/`** (stratified by body part). Writes **`Dataset/testing_results/splits.json`**.

**Usage:**

```bash
python Codes/testing/build_splits.py
python Codes/testing/build_splits.py --seed 0 --train 0.6 --val 0.2 --test 0.2
```

### predict/ (run_test_*.py)

One script per model; each writes to **`Dataset/testing_results/<ModelSubfolder>/`** (e.g. **GPT-4o/**, **GPT-5/**, **MedGemma-4B/**, **Qwen-14B/**, **Phi-4-mini/**).

**Usage:**

```bash
python Codes/testing/build_splits.py
export OPENAI_API_KEY=your_key_here
python Codes/testing/predict/run_test_gpt4o.py
python Codes/testing/predict/run_test_gpt5.py
python Codes/testing/predict/run_test_medgemma.py
python Codes/testing/predict/run_test_qwen14b.py
python Codes/testing/predict/run_test_phi4mini.py
python Codes/testing/predict/run_test_gpt4o.py --dry-run
python Codes/testing/predict/run_test_gpt4o.py --run-train   # also run on train split
```

**Training set – inference vs fine-tuning:**

- **Inference on train:** `predict/run_test_gpt4o.py --run-train` runs GPT-4o on the train split and writes `predictions_train.json` and `metrics_train.json` (no model change).
- **Fine-tuning:** Run **`prepare_finetune_gpt4o.py`** to build `Dataset/testing_results/finetune_train.jsonl` (OpenAI chat format). Upload in the [OpenAI Fine-tuning](https://platform.openai.com/finetune) dashboard, create a fine-tuning job, then run **`predict/run_test_gpt4o.py --model ft:gpt-4o:org:xxx`** to evaluate the fine-tuned model. See **`Codes/testing/README.md`** for full steps.

---

## rag_pageindex/

PageIndex RAG over the two policy PDFs in **`policies/`**. See **`Codes/rag_pageindex/README.md`** for details.

### pageindex_rag.py

Submit PDFs to PageIndex, check status, and query with natural language.

**Usage:**

```bash
export PAGEINDEX_API_KEY=your_key_here
python Codes/rag_pageindex/pageindex_rag.py submit
python Codes/rag_pageindex/pageindex_rag.py status
python Codes/rag_pageindex/pageindex_rag.py query "When is MRI ankle without contrast indicated?"
```

### extract_test_pages.py

Extract the first N pages of the MSK guideline to **`policies/test_msk_first_pages.pdf`** to save credits. Then use **`pageindex_rag.py submit --test`** and **`query ... --test`**.

**Usage:**

```bash
python Codes/rag_pageindex/extract_test_pages.py
python Codes/rag_pageindex/extract_test_pages.py --pages 10
```

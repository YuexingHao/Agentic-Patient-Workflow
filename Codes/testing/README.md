# Codes/testing

Run the **test-cases** folder through train / validation / test splits and evaluate with multiple models (GPT-4o, GPT-5, MedGemma, Qwen-14B, Phi-4-mini). Results go to **`Dataset/testing_results`**.

## Workflow

1. **Build splits** – Split all test-case JSONs under `test-cases/` into train, validation, and test (stratified by body part).
2. **Dry run (optional)** – Validate the pipeline without calling APIs or loading models: run a predict script with `--dry-run --run-train` and/or run **`run_finetune_medgemma.py --dry-run`** to check splits and fine-tuning data.
3. **Run model** – Use a script in **`predict/`** to run a model on the validation and test splits; predictions and metrics are written to `Dataset/testing_results/<ModelSubfolder>/` (e.g. `GPT-4o/`, `MedGemma-4B/`, etc.).

## Scripts

### build_splits.py

Builds **train / validation / test** splits from `test-cases/` using a stratified split by body part so each split has a similar distribution of body parts.

**Output:** `Dataset/testing_results/splits.json` with:

- `train`, `validation`, `test`: lists of `test_id`
- `meta`: seed, ratios, counts

**Usage** (from project root):

```bash
python Codes/testing/build_splits.py
python Codes/testing/build_splits.py --seed 0 --train 0.6 --val 0.2 --test 0.2
python Codes/testing/build_splits.py --output-dir /path/to/custom/dir
```

**Defaults:** seed=42, train=0.6, val=0.2, test=0.2.

---

### predict/ (model runners)

Same layout as **preliminary_testing/predict/**: one script per model. Each reads `Dataset/testing_results/splits.json` and test-case JSONs from `test-cases/`, runs the model on validation and test (and optionally train with `--run-train`), and writes predictions and metrics into a model-specific subfolder under `Dataset/testing_results/`.

| Script | Model | Output subfolder | Requirements |
|--------|--------|-------------------|--------------|
| **run_test_gpt4o.py** | OpenAI GPT-4o | `GPT-4o/` | `openai`, `OPENAI_API_KEY` |
| **run_test_gpt5.py** | OpenAI GPT-5 | `GPT-5/` | `openai`, `OPENAI_API_KEY` |
| **run_test_medgemma.py** | Hugging Face google/medgemma-4b-it | `MedGemma-4B/` | `transformers`, `torch`, `accelerate` |
| **run_test_qwen14b.py** | Hugging Face Qwen 14B | `Qwen-14B/` | `transformers`, `torch`, `accelerate` |
| **run_test_phi4mini.py** | Hugging Face microsoft/Phi-4-mini-instruct | `Phi-4-mini/` | `transformers>=4.49`, `torch`, `accelerate` |

**Output** (per model subfolder): `predictions_validation.json`, `predictions_test.json`, `metrics_validation.json`, `metrics_test.json`; with `--run-train` also `predictions_train.json`, `metrics_train.json`.

**Usage** (from project root):

```bash
python Codes/testing/build_splits.py
export OPENAI_API_KEY=your_key_here
python Codes/testing/predict/run_test_gpt4o.py
python Codes/testing/predict/run_test_gpt5.py
python Codes/testing/predict/run_test_medgemma.py
python Codes/testing/predict/run_test_qwen14b.py
python Codes/testing/predict/run_test_phi4mini.py

# Optional: dry-run, run train split, override model
python Codes/testing/predict/run_test_gpt4o.py --dry-run --run-train
python Codes/testing/predict/run_test_gpt4o.py --model ft:gpt-4o:org:xxx   # fine-tuned model
python Codes/testing/predict/run_test_phi4mini.py --attn-implementation eager   # V100 or earlier
```

Train is not run by default; use `--run-train` to also produce train predictions and metrics.

---

### Dry run on train/validation/test splits

To validate the full pipeline **without** calling any API or loading a model:

```bash
python Codes/testing/build_splits.py
python Codes/testing/predict/run_test_medgemma.py --dry-run --run-train
```

This uses the same splits and case loading as real runs; `--dry-run` sets `predicted_decision = decision` (expected) and writes predictions/metrics so you can confirm train/validation/test counts and file layout.

---

### Fine-tuning MedGemma 4B

Fine-tune **MedGemma 4B** on the train split (LoRA/SFT) so it learns your prior-auth format. Same message format as **`predict/run_test_medgemma.py`**.

**Step 1 – Dry run (validate splits and data)**

```bash
python Codes/testing/build_splits.py
python Codes/testing/run_finetune_medgemma.py --dry-run
```

This checks `splits.json`, that test-cases are found for each split, and (if present) the fine-tuning JSONL. No model is loaded.

**Step 2 – Prepare fine-tuning JSONL**

```bash
python Codes/testing/prepare_finetune_medgemma.py
python Codes/testing/prepare_finetune_medgemma.py --include-validation
```

**Output:** `Dataset/testing_results/finetune_medgemma_train.jsonl`, optionally `finetune_medgemma_validation.jsonl`.

**Step 3 – Dry run again (optional)**

```bash
python Codes/testing/run_finetune_medgemma.py --dry-run
```

Confirms the JSONL is readable and shows one example.

**Step 4 – Run fine-tuning**

Requires: `pip install trl peft datasets transformers accelerate`.

```bash
python Codes/testing/run_finetune_medgemma.py
python Codes/testing/run_finetune_medgemma.py --max-steps 200 --output-dir Dataset/testing_results/medgemma_finetuned
```

Adapter and tokenizer are saved to `Dataset/testing_results/medgemma_finetuned/` (or `--output-dir`). Load that path with **`predict/run_test_medgemma.py --model /path/to/medgemma_finetuned`** to evaluate on validation/test.

---

### prepare_finetune_medgemma.py

Builds **Hugging Face fine-tuning JSONL** from the train (and optionally validation) split. Same message format as **`predict/run_test_medgemma.py`**.

**Output:** `Dataset/testing_results/finetune_medgemma_train.jsonl`, optionally `finetune_medgemma_validation.jsonl`.

**Usage:**

```bash
python Codes/testing/prepare_finetune_medgemma.py
python Codes/testing/prepare_finetune_medgemma.py --include-validation
```

---

### run_finetune_medgemma.py

Fine-tunes **MedGemma 4B** on the train split using LoRA and TRL’s SFTTrainer. With **`--dry-run`**, only validates splits and data (no model, no training).

**Usage:**

```bash
python Codes/testing/run_finetune_medgemma.py --dry-run
python Codes/testing/run_finetune_medgemma.py --max-steps 100 --batch-size 2
```

---

## Dataset layout

- **`Dataset/testing_results/`**
  - `splits.json` – train/validation/test `test_id` lists and meta (from `build_splits.py`).
  - `finetune_train.jsonl`, optionally `finetune_validation.jsonl` – OpenAI fine-tuning data (from `prepare_finetune_gpt4o.py`).
  - `finetune_medgemma_train.jsonl`, optionally `finetune_medgemma_validation.jsonl` – MedGemma fine-tuning data (from `prepare_finetune_medgemma.py`).
  - **`medgemma_finetuned/`** – MedGemma LoRA adapter and tokenizer (from `run_finetune_medgemma.py`).
  - **`GPT-4o/`**, **`GPT-5/`**, **`MedGemma-4B/`**, **`Qwen-14B/`**, **`Phi-4-mini/`** – per-model predictions and metrics (from `predict/run_test_*.py`):
    - `predictions_validation.json`, `predictions_test.json` (and `predictions_train.json` with `--run-train`)
    - `metrics_validation.json`, `metrics_test.json` (and `metrics_train.json` with `--run-train`)

---

## Using the training set

You can use the training split in two ways:

### 1. Inference only (no training)

Run GPT-4o on the **train** split the same way as validation/test: get predictions and metrics without changing the model.

```bash
python Codes/testing/predict/run_test_gpt4o.py --run-train
```

This writes `Dataset/testing_results/GPT-4o/predictions_train.json` and `metrics_train.json`. Use this to see baseline performance on the training set or to compare base vs fine-tuned later.

### 2. Fine-tuning GPT-4o

Use the training set to **fine-tune** GPT-4o so the model learns your prior-auth decision format and domain. After fine-tuning, run inference with the fine-tuned model ID on validation/test.

**Step 1 – Prepare JSONL** (same system/user/assistant format as `run_test_gpt4o.py`):

```bash
python Codes/testing/build_splits.py
python Codes/testing/prepare_finetune_gpt4o.py
python Codes/testing/prepare_finetune_gpt4o.py --include-validation   # optional: also write validation JSONL for OpenAI
```

**Output:** `Dataset/testing_results/finetune_train.jsonl` (and optionally `finetune_validation.jsonl`). Each line is one chat example: system prompt + user (procedure/narrative) + assistant (Decision + Reasoning from expected_output).

**Step 2 – Upload and create fine-tuning job**

- **Dashboard:** [OpenAI Fine-tuning](https://platform.openai.com/finetune) → Create → upload `finetune_train.jsonl` (purpose: fine-tune), choose base model (e.g. gpt-4o), optionally add validation file.
- **API:** Upload file with `purpose="fine-tune"`, then create a job with `training_file` and `model` (see [Fine-tuning API](https://platform.openai.com/docs/api-reference/fine-tuning)).

**Step 3 – Run inference with the fine-tuned model**

When the job completes, copy the `fine_tuned_model` ID (e.g. `ft:gpt-4o:org:xxx`) and run:

```bash
python Codes/testing/predict/run_test_gpt4o.py --model ft:gpt-4o:org:xxx
```

Compare metrics on validation/test to the base model to see if fine-tuning helped. You can also use `--run-train` to see train-set metrics.

---

### prepare_finetune_gpt4o.py

Builds **OpenAI fine-tuning JSONL** from the **train** (and optionally validation) split. Same prompt/format as `predict/run_test_gpt4o.py` so the fine-tuned model can be evaluated with that script.

**Output:** `Dataset/testing_results/finetune_train.jsonl`, optionally `finetune_validation.jsonl`.

**Usage:**

```bash
python Codes/testing/prepare_finetune_gpt4o.py
python Codes/testing/prepare_finetune_gpt4o.py --include-validation
python Codes/testing/prepare_finetune_gpt4o.py --splits /path/to/splits.json
```

OpenAI requires at least 10 training examples; the script warns if there are fewer.

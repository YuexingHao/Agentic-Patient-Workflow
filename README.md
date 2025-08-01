# Novitas Model-Ops & Knowledge-Base Repository

This repository powers the **intelligence layer** for the Novitas Health Concierge web-application. It owns every phase of the machine-learning lifecycle—from ingestion of heterogeneous healthcare data, through training and evaluation of proprietary language models, to secure retrieval and runtime serving.

> **Scope**: multi-category datasets (e.g., _medication-info_, _symptom-data_, _provider-directory_, _epidemiology_), multiple model families (small specialised, large general), complete MLOps, security, compliance, and CI/CD.

---

## 1 Core Concepts

| Term                 | Meaning                                                                                                 |
| -------------------- | ------------------------------------------------------------------------------------------------------- |
| **Dataset Category** | Logical topic / domain such as `medication-info`, `symptom-data`, `provider-directory`, `epidemiology`. |
| **Model Family**     | Codebase that trains one or more models on one or several categories (e.g. `bert-small`, `gpt-light`).  |
| **Model Variant**    | Concrete checkpoint: `medication-bert-small-v2.3`, `health-gpt-light-v1.1`.                             |
| **Data Version**     | Frozen snapshot of all inputs that generated a model variant (tracked with DVC/Git-LFS).                |

Everything in the repo—paths, experiment tags, CI jobs—references **category**, **model family**, **variant**, and **data version** for end-to-end traceability.

---

## 2 Repository Layout (top-level)

```
├── data/                     # raw & interim data (DVC-tracked; one subdir per category)
│   ├── medication-info/      # example category
│   ├── symptom-data/         # example category
│   ├── provider-directory/   # example category
│   └── epidemiology/         # example category
│
├── datasets/                 # processed, ready-to-train splits
│   └── <category>/v<hash>/   # train.arrow  val.arrow  test.arrow  + README
│
├── models/
│   ├── medication-info/      # specialised small models
│   │   └── bert-small/
│   ├── symptom-data/
│   │   └── bert-small/
│   └── general-health/       # large / general models
│       └── gpt-light/
│
├── experiments/              # Hydra configs + results YAML / MLflow links
├── pipelines/                # ingestion → cleaning → embedding → split stages
│   ├── ingest_<category>.py
│   ├── chunk_clean_<category>.py
│   └── embed_<category>.py
│
├── training/                 # generic training harness
│   ├── train.py
│   └── modules/              # custom layers / adapters
│
├── evaluation/               # metrics & safety checks
│   ├── eval.py
│   └── metrics/
│
├── registry/                 # thin MLflow wrapper for promotion
├── api/                      # FastAPI retrieval & inference service
│   ├── main.py
│   └── routers/
│
├── infra/                    # Terraform / Pulumi / Helm charts
├── docker/                   # container images (CUDA, API)
├── tests/                    # pytest units & integration
├── .github/workflows/        # CI / CD pipelines
│   ├── ci.yml
│   └── nightly_train.yml
│
├── dvc.yaml                  # single DAG orchestrating all categories & stages
├── Makefile                  # developer shortcuts
├── scripts/                  # CLI wrappers
├── .env.example              # sample secrets
└── .pre-commit-config.yaml
```

---

## 3 Data & Pipeline Stages (DVC)

| Stage                        | Description                                                                                  | Output                                |
| ---------------------------- | -------------------------------------------------------------------------------------------- | ------------------------------------- |
| **ingest\_<category>**       | Pull raw PDFs/CSVs/APIs, save under `data/<cat>/raw/`; write provenance metadata.            | Raw data + `meta.json`                |
| **chunk*clean*<category>**   | Token-aware chunking, text cleaning, optional PHI redaction.                                 | Clean chunks in `data/<cat>/interim/` |
| **embed\_<category>**        | Generate vector embeddings (backend selectable per cat); push to vector store with metadata. | Vectors in Postgres-pgvector / Qdrant |
| **split\_<category>**        | Deterministic hash split into train/val/test; unit-tests ensure no leakage.                  | Arrow/Parquet files in `datasets/`    |
| **train\_<model_family>**    | Hydra-driven fine-tuning (PyTorch/Transformers).                                             | Checkpoint, metrics.json              |
| **evaluate\_<model_family>** | Task metrics (EM/F1/Rouge) + safety/bias/PHI checks.                                         | eval_metrics.json                     |
| **register\_<model_family>** | On pass, push to MLflow Registry, tag staging/prod; trigger inference-API build.             | Registry entry, Docker image          |

---

## 4 Retrieval & Inference API

- **Hybrid Search**: BM25 keyword + vector similarity.
- **Dynamic Routing**: Auto-detect query category → choose dataset & model.
- **Endpoints**
  - `GET /query?category=auto` → context chunks + citations
  - `POST /chat` (stream) → full answer using selected model
- **Auth**: Valid Auth0 JWT required; role determines category access.

---

## 5 Security, Compliance & Safety

- PHI encrypted at rest (S3 SSE-KMS, Postgres TDE, Qdrant TLS/AES).
- De-identification utilities (Microsoft Presidio regex + ML)
- Pre-commit hooks: `detect-secrets`, `lint-phi`.
- Evaluation stage runs toxicity, bias, hallucination, HIPAA checks—pipeline fails on violations.
- Audit logs: Postgres table + MLflow events. Artifacts retained 7 years.
- GitHub Actions use OIDC to assume least-privilege cloud roles; no plain secrets in repo.

---

## 6 Continuous Integration / Delivery

### `ci.yml`

1. `pre-commit run --all-files`
2. `pytest -m unit`
3. Restore light DVC cache → `dvc repro --targets split_symptom-data --pull` (fast smoke)

### `nightly_train.yml`

- Matrix over `category` × `model_family`.
- GPU runner reproduces `train_*` & downstream stages.
- On success: model → MLflow, image build, deploy to **staging**.
- Manual promotion to **production** via GitHub Release or chat-ops `/promote`.

---

## 7 Developer Quick Start

```bash
# Clone and set up
brew install dvc pre-commit
pip install -r requirements.txt
pre-commit install

# Bring up local services
make dev-up              # pgvector, qdrant, mlflow

# Ingest and process one category (example)
make ingest cat=symptom-data
make repro stage=split_symptom-data

# Train & Evaluate
python training/train.py experiment=bert-small lr=3e-5
python evaluation/eval.py ckpt=.../checkpoint.pt

# Serve locally
make api                  # http://localhost:8000
```

---

## 8 Decisions & Defaults

- **Vector store**: dev = Postgres-pgvector; prod = Qdrant.
- **Experiment tracking & registry**: MLflow.
- **Data versioning**: DVC + Git-LFS, remote on S3 (configurable).
- **Containers**: CUDA 11.8 base, Alpine slim for API.
- **Orchestration**: Kubernetes manifests provided; ECS task definition optional.

Override any of these defaults in `infra/` or `scripts/config.py`.

---

## 9 Roadmap

- [ ] Scaffold directory structure & placeholder scripts.
- [ ] Add `docker-compose.yml` for dev services.
- [ ] Implement sample ingestion + embed pipeline.
- [ ] Provide toy dataset & baseline model for CI smoke.
- [ ] Harden security hooks (PHI lint, OIDC roles).
- [ ] Write full documentation in `docs/` with UML & sequence diagrams.

---

_Author: Novitas Engineering_

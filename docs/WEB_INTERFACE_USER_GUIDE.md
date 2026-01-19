# Web Interface Guide

Short guide for the Novitas web UI. This is the only UI guide to keep things
simple and current.

---

## Quick Start

1. Install dependencies:
   ```bash
   pip install -r requirements/all.txt
   ```
2. Configure `.env` (see `env.example` for required vars).
3. Start the server:
   ```bash
   make web
   ```
4. Open `http://localhost:5001`.

---

## Pages & What They Do

### Upload
- Upload files to the S3 raw bucket.
- Select a dataset category before uploading.

### Upload History
- Tracks every upload with status: `pending`, `processing`, `complete`, `failed`.
- Use **Process** to run AI extraction (or reprocess).

### Raw Bucket
- S3 view of raw files.
- Shows processing status based on Upload History.

### Processed Data
- Requires selecting a category before results load.
- Search covers all string fields (via `search_text` on processed items).
- Review, approve/reject, and export data as CSV or JSON.

---

## Troubleshooting (Common)

- **Server won’t start**: ensure Python 3.11+ and dependencies are installed.
- **No data showing in Processed Data**: select a category first.
- **Upload fails**: verify `.env` S3 credentials and bucket.

---

## API Endpoints (Basic)

- `GET /api/health`
- `GET /api/categories`
- `GET /api/upload-history`
- `GET /api/raw-bucket`
- `POST /api/process-file`
- `GET /api/processed-data`
- `GET /api/processed-data/export`

---

_Last Updated: January 2026_

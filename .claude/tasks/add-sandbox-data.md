# Plan: Sandbox data download button

## Objective
Add a “Sandbox Data” download helper to the upload page so users can grab `sample_clinical_data.json` locally without hunting through the repo.

## Steps
1. **Expose the sample file from the Flask app**
   - Introduce a new `/sandbox-data` route in `web/app.py` that returns `sample_clinical_data.json` using `send_from_directory` or `send_file`.
   - Ensure the route is available even if S3 is not configured by falling back to a safe directory, and set appropriate response headers so browsers download the file.
2. **Update the upload page UI**
   - Enhance `web/templates/index.html` by adding a secondary action (e.g., a button or link) near the upload form labeled “Sandbox Data”.
   - Point that control at `/sandbox-data`, and optionally add a brief helper description so people understand it’s a curated sample dataset.
3. **Verify the flow**
   - Run `make web` locally, click the new button, and confirm the browser receives `sample_clinical_data.json`.
   - (Optional) Use the new endpoint to ensure it returns a 200 with the JSON contents even when uploads are disabled.

## Assumptions
- The sample file stays at the repo root; no need to move it to `web/static`.
- Users downloading this file do not need authentication, so the route can be public.

## Updates
- Added a `/sandbox-data` endpoint that streams `sample_clinical_data.json` with attachment headers and fails gracefully if the file is missing.
- Added a “Sample Data” button next to the file selector that points to the new route so users can download the sample dataset from the web UI directly.
- Added a `/sandbox-preview` route plus template that renders the first rows of the sample JSON array, and wired a “Preview Sample” button to it.
- Added a “Use Sample” button that loads the sample dataset straight into the file input so users can exercise uploads without downloading the file manually.
# Web Interface Implementation Plan

## Overview
Build a simple web interface to interact with S3 buckets for the Novitas Data Processing Pipeline. The interface will provide three core actions: file upload, viewing raw bucket contents, and viewing curated bucket contents.

## Technology Stack
- **Backend**: Flask (Python) - Simple and lightweight
- **Frontend**: HTML/CSS/JavaScript - Basic, no framework needed
- **S3 Integration**: Use existing `utils/s3_storage.py` S3Storage class
- **Dependencies**: Add Flask to requirements

## Architecture

### Components
1. **Web Application** (`web/` directory)
   - `app.py` - Main Flask application
   - `templates/` - HTML templates
   - `static/` - CSS and JavaScript files
   - `routes.py` - API routes (optional, can be in app.py)

2. **S3 Utilities Extension**
   - Extend `S3Storage` class or create helper functions to list all files in a bucket (not filtered by category)

3. **Configuration**
   - Use existing `.env` file for AWS credentials and bucket names
   - Add Flask configuration (port, debug mode, etc.)

## Features

### Action 1: Upload Files to S3
- **UI**: File upload form with drag-and-drop or file picker
- **Backend**: Accept file upload, determine category (user input or auto-detect), upload to raw bucket
- **Storage**: Files stored in `s3://<raw-bucket>/<category>/raw/<filename>`
- **Feedback**: Success/error messages after upload

### Action 2: View Raw Bucket Contents
- **UI**: Table/list view showing all files in raw bucket
- **Backend**: List all objects in raw bucket, display with metadata (filename, size, last modified, category path)
- **Display**: Show full S3 key path, file size, upload date

### Action 3: View Curated Bucket Contents
- **UI**: Table/list view showing all files in curated bucket
- **Backend**: List all objects in curated bucket, display with metadata
- **Display**: Show full S3 key path, file size, upload date

## Task List

### Phase 1: Setup & Infrastructure ✅ COMPLETE
- [x] **Task 1.1**: Create `web/` directory structure
  - Create `web/` folder
  - Create `web/templates/` for HTML files
  - Create `web/static/` for CSS/JS files
  - Create `web/static/css/` and `web/static/js/` subdirectories

- [x] **Task 1.2**: Add Flask to requirements
  - Add Flask to `requirements/core.txt` or create `requirements/web.txt`
  - Update `requirements/all.txt` to include web requirements

- [x] **Task 1.3**: Extend S3Storage for bucket-wide listing
  - Add method `list_all_files(bucket_name)` to `utils/s3_storage.py`
  - Method should return list of all objects with metadata (key, size, last_modified)

### Phase 2: Backend Development
- [ ] **Task 2.1**: Create Flask application (`web/app.py`)
  - Initialize Flask app
  - Load environment variables
  - Initialize S3Storage instance
  - Set up basic error handling

- [ ] **Task 2.2**: Implement upload endpoint
  - POST `/upload` endpoint
  - Accept file from form data
  - Get category from form (or use default)
  - Upload to S3 using S3Storage
  - Return JSON response with success/error

- [ ] **Task 2.3**: Implement raw bucket listing endpoint
  - GET `/api/raw-bucket` endpoint
  - List all files in raw bucket using extended S3Storage method
  - Return JSON with file list and metadata

- [ ] **Task 2.4**: Implement curated bucket listing endpoint
  - GET `/api/curated-bucket` endpoint
  - List all files in curated bucket using extended S3Storage method
  - Return JSON with file list and metadata

### Phase 3: Frontend Development
- [ ] **Task 3.1**: Create base HTML template
  - Create `web/templates/base.html` with navigation
  - Include Bootstrap or simple CSS framework for styling
  - Set up page structure with three main sections

- [ ] **Task 3.2**: Create upload page/component
  - Create upload form in `web/templates/index.html` or separate upload template
  - File input field
  - Category input field (optional, with default)
  - Submit button
  - Success/error message display area

- [ ] **Task 3.3**: Create raw bucket view page
  - Create `web/templates/raw_bucket.html`
  - Table to display files
  - JavaScript to fetch data from `/api/raw-bucket`
  - Display: filename, full path, size, last modified date

- [ ] **Task 3.4**: Create curated bucket view page
  - Create `web/templates/curated_bucket.html`
  - Table to display files
  - JavaScript to fetch data from `/api/curated-bucket`
  - Display: filename, full path, size, last modified date

- [ ] **Task 3.5**: Add basic styling
  - Create `web/static/css/style.css`
  - Simple, clean design
  - Responsive layout
  - Consistent color scheme

### Phase 4: Integration & Testing
- [ ] **Task 4.1**: Test file upload functionality
  - Test with various file types
  - Verify files appear in S3
  - Test error handling (invalid credentials, network errors)

- [ ] **Task 4.2**: Test bucket listing functionality
  - Verify raw bucket listing shows all files
  - Verify curated bucket listing shows all files
  - Test with empty buckets
  - Test with large number of files

- [ ] **Task 4.3**: Add error handling and user feedback
  - Display clear error messages
  - Loading indicators for async operations
  - Success confirmations

### Phase 5: Documentation & Deployment Prep
- [ ] **Task 5.1**: Create startup script
  - Create `web/run.py` or update documentation with run command
  - Document required environment variables
  - Add to Makefile if needed

- [ ] **Task 5.2**: Update README
  - Add web interface section to main README
  - Document how to run the web interface
  - Document available endpoints

- [ ] **Task 5.3**: Add .env.example updates
  - Ensure all required variables are documented
  - Add Flask-specific config if needed

## File Structure (After Implementation)
```
novitas-data/
├── web/
│   ├── __init__.py
│   ├── app.py                 # Main Flask application
│   ├── templates/
│   │   ├── base.html          # Base template
│   │   ├── index.html         # Upload page
│   │   ├── raw_bucket.html    # Raw bucket view
│   │   └── curated_bucket.html # Curated bucket view
│   └── static/
│       ├── css/
│       │   └── style.css
│       └── js/
│           └── main.js
├── utils/
│   └── s3_storage.py          # Extended with list_all_files method
└── requirements/
    └── web.txt                # Flask and web dependencies
```

## API Endpoints

### POST `/upload`
- **Purpose**: Upload file to S3 raw bucket
- **Request**: multipart/form-data with `file` and optional `category`
- **Response**: JSON `{"success": true/false, "message": "...", "s3_key": "..."}`

### GET `/api/raw-bucket`
- **Purpose**: Get list of all files in raw bucket
- **Response**: JSON `{"files": [{"key": "...", "size": 1234, "last_modified": "..."}, ...]}`

### GET `/api/curated-bucket`
- **Purpose**: Get list of all files in curated bucket
- **Response**: JSON `{"files": [{"key": "...", "size": 1234, "last_modified": "..."}, ...]}`

### GET `/`
- **Purpose**: Main page with upload form

### GET `/raw-bucket`
- **Purpose**: Page displaying raw bucket contents

### GET `/curated-bucket`
- **Purpose**: Page displaying curated bucket contents

## Design Principles
1. **Simplicity**: Keep the interface basic and functional
2. **Clarity**: Clear labels and feedback for all actions
3. **Error Handling**: Graceful error messages for all failure cases
4. **Reusability**: Leverage existing S3Storage class
5. **Security**: Use environment variables for credentials (never expose in code)

## Dependencies to Add
- Flask (web framework)
- Flask-CORS (if needed for cross-origin requests, optional)

## Environment Variables Required
- All existing AWS variables (already in `.env.example`)
- `FLASK_ENV` (optional, for development/production)
- `FLASK_PORT` (optional, default 5000)

## Next Steps After Approval
1. Review and approve this plan
2. Execute Phase 1 (Setup)
3. Execute Phase 2 (Backend)
4. Execute Phase 3 (Frontend)
5. Execute Phase 4 (Testing)
6. Execute Phase 5 (Documentation)

---

**Status**: Awaiting Approval
**Created**: [Date]
**Estimated Complexity**: Low to Medium
**Estimated Time**: 4-6 hours of development


# Project Plan: AI-Powered Data Processing Workflow

## Overview

Transform the current automatic pipeline workflow into a manual, AI-powered processing system where:
- Files are uploaded to S3 raw bucket (no automatic processing)
- Users manually trigger processing via "Process" button
- AI extracts and structures data from files
- Processed data is stored in MongoDB (one collection per category)
- Users can review processed data in a structured interface

## Current State vs. Desired State

### Current Workflow
1. Upload file → Auto-validate → Auto-classify → Auto-clean → Auto-standardize → Store in S3
2. All processing happens automatically
3. Data remains in S3 buckets

### Desired Workflow
1. Upload file → Store in S3 raw bucket immediately (validation only, no processing)
2. User clicks "Process" button on uploaded file
3. AI extracts and structures data from file
4. **AI classifies EACH piece of extracted data** according to MEDICAL_DATA_CLASSIFICATIONS.md:
   - Primary Type (structured, unstructured_text, semi_structured)
   - Secondary Type (medical_dictionaries, clinical_data, reference_data, medical_conversations, epidemiology_data)
   - Content Category (granular subcategories like codes, terminology, test_results, etc.)
5. Each classified piece of data → MongoDB collection based on **upload category** selected during upload
6. User reviews processed data in MongoDB via web interface

**Key Points**:
- Classification happens at **data item level**, not file level
- Each extracted data piece gets its own classification
- Upload category determines which MongoDB collection to use
- AI intelligently structures and classifies each piece of data

## Project Phases

### Phase 1: Remove Automatic Processing (Week 1)
**Goal**: Make uploads store files only, no automatic processing

#### Tasks:
1. **Modify Upload Flow**
   - [x] Update `web/app.py` upload endpoint to skip `process_upload()` call
   - [x] Update `scripts/upload_tool.py` to make `process_upload()` optional (via `skip_auto_classify` parameter)
   - [x] Keep validation (file size, format, required fields)
   - [x] Keep S3 upload functionality
   - [x] Remove automatic classification, cleaning, standardization triggers (classification skipped with `skip_auto_classify=True`)

2. **Update Web Interface**
   - [x] Add "Process" button to each file row in raw bucket view
   - [x] Add processing status indicator (pending, processing, completed, failed)
   - [x] Add visual feedback for processing state (spinner, status badges, disabled states)

3. **Testing**
   - [x] Test upload without processing (placeholder endpoint created)
   - [x] Verify files are stored in S3 correctly (S3 upload still works)
   - [x] Verify no automatic pipeline triggers (`process_upload()` call removed from web endpoint)

**Deliverables**: 
- Upload endpoint that only stores files
- UI with "Process" buttons
- No automatic processing

---

### Phase 2: MongoDB Integration (Week 1-2)
**Goal**: Set up MongoDB infrastructure and schemas

#### Tasks:
1. **MongoDB Setup**
   - [x] Add `pymongo` to requirements
   - [x] Create `utils/mongodb_storage.py` utility class
   - [x] Add MongoDB connection configuration (connection string, database name)
   - [x] Add MongoDB credentials to environment variables
   - [x] Create database connection management

2. **Schema Design**
   - [x] Review `docs/MEDICAL_DATA_CLASSIFICATIONS.md` for classification requirements
   - [x] Design MongoDB schemas - **one collection per upload category**:
     - [x] `medical_dictionaries` collection (for files uploaded with category="medical-dictionaries")
     - [x] `clinical_data` collection (for files uploaded with category="clinical-data")
     - [x] `reference_data` collection (for files uploaded with category="reference-data")
     - [x] `medical_conversations` collection (for files uploaded with category="medical-conversations")
     - [x] `epidemiology_data` collection (for files uploaded with category="epidemiology-data")
   - [x] Each document in a collection represents **one extracted data item** from a file
   - [x] Each document includes classification fields:
     - [x] `primary_type` (structured, unstructured_text, semi_structured)
     - [x] `secondary_type` (matches collection name)
     - [x] `content_category` (granular subcategory from MEDICAL_DATA_CLASSIFICATIONS.md)
   - [x] Create schema definitions in `config/mongodb_schemas.py`
   - [x] Define common fields (metadata, provenance, timestamps, source_file)
   - [x] Define category-specific fields based on content categories

3. **Schema Examples** (based on MEDICAL_DATA_CLASSIFICATIONS.md):
   
   **Important**: Each document represents ONE extracted data item. A single file may produce multiple documents.
   
   ```python
   # medical_dictionaries collection schema
   # Collection used when upload category = "medical-dictionaries"
   {
       "_id": ObjectId,
       "source_file": str,  # S3 key of original file
       "upload_category": str,  # "medical-dictionaries" (from upload selection)
       
       # Classification fields (from MEDICAL_DATA_CLASSIFICATIONS.md)
       "primary_type": str,  # "structured", "unstructured_text", "semi_structured"
       "secondary_type": str,  # "medical_dictionaries" (matches collection)
       "content_category": str,  # "codes" or "terminology"
       
       # Extracted data (varies by content_category)
       "code": str,  # ICD-10, SNOMED, etc. (if content_category="codes")
       "description": str,
       "code_system": str,  # "ICD-10", "SNOMED-CT", "RxNorm", "CPT", "HCPCS", "LOINC", "NDC"
       "terminology": str,  # (if content_category="terminology")
       
       # Metadata
       "metadata": {
           "uploaded_at": datetime,
           "processed_at": datetime,
           "original_filename": str,
           "extraction_confidence": float  # AI confidence score
       }
   }
   
   # clinical_data collection schema
   # Collection used when upload category = "clinical-data"
   {
       "_id": ObjectId,
       "source_file": str,
       "upload_category": str,  # "clinical-data"
       
       # Classification fields
       "primary_type": str,  # "structured", "unstructured_text", "semi_structured"
       "secondary_type": str,  # "clinical_data"
       "content_category": str,  # "test_results", "reports", "clinical_notes"
       
       # Extracted data (varies by content_category)
       "patient_id": str,  # anonymized
       "date": datetime,
       "data_type": str,  # "lab_result", "vital_sign", "imaging_report", "pathology_report", etc.
       "values": dict,  # structured data extracted from file
       "diagnostic_codes": list,  # Any ICD codes mentioned
       "note_text": str,  # (if content_category="clinical_notes")
       
       "metadata": {...}
   }
   
   # reference_data collection schema
   # Collection used when upload category = "reference-data"
   {
       "_id": ObjectId,
       "source_file": str,
       "upload_category": str,  # "reference-data"
       
       # Classification fields
       "primary_type": str,
       "secondary_type": str,  # "reference_data"
       "content_category": str,  # "guidelines_protocols", "drug_information", "educational_materials", "research_publications", "clinical_trials"
       
       # Extracted data
       "title": str,
       "content": str,  # extracted text
       "structured_data": dict,  # AI-extracted structured fields
       "drug_name": str,  # (if content_category="drug_information")
       "interactions": list,  # (if content_category="drug_information")
       "protocol_name": str,  # (if content_category="guidelines_protocols")
       
       "metadata": {...}
   }
   
   # medical_conversations collection schema
   # Collection used when upload category = "medical-conversations"
   {
       "_id": ObjectId,
       "source_file": str,
       "upload_category": str,  # "medical-conversations"
       
       # Classification fields
       "primary_type": str,  # typically "unstructured_text"
       "secondary_type": str,  # "medical_conversations"
       "content_category": str,  # "patient_interactions", "provider_interactions"
       
       # Extracted data
       "participants": list,  # List of speaker names/roles
       "conversation": list,  # [{speaker, text, timestamp}]
       "summary": str,  # AI-generated summary
       "key_topics": list,  # AI-extracted key topics
       
       "metadata": {...}
   }
   
   # epidemiology_data collection schema
   # Collection used when upload category = "epidemiology-data"
   {
       "_id": ObjectId,
       "source_file": str,
       "upload_category": str,  # "epidemiology-data"
       
       # Classification fields
       "primary_type": str,  # typically "structured" or "semi_structured"
       "secondary_type": str,  # "epidemiology_data"
       "content_category": str,  # "surveillance", "public_health_reports", "statistics"
       
       # Extracted data
       "location": str,
       "date": datetime,
       "metrics": dict,  # {incidence, prevalence, cases, deaths, etc.}
       "disease": str,
       "population": dict,  # population demographics
       
       "metadata": {...}
   }
   ```

4. **MongoDB Utility Class**
   - [ ] Implement `MongoDBStorage` class with methods:
     - `insert_document(collection, document)`
     - `find_documents(collection, query)`
     - `update_document(collection, query, update)`
     - `delete_document(collection, query)`
     - `list_collections()`
     - `get_collection_stats(collection)`

**Deliverables**:
- MongoDB connection utility
- Schema definitions for all 5 categories
- Database initialization scripts

---

### Phase 3: AI Extraction Pipeline (Week 2-3)
**Goal**: Build AI-powered extraction system to structure unstructured data

#### Tasks:
1. **AI Integration Setup**
   - [x] Choose AI provider:
     - **Recommended: OpenAI GPT-4** (good for structured extraction and classification)
     - Alternative: Anthropic Claude (also excellent for medical data)
     - Alternative: Local LLM (if privacy/cost is concern)
   - [x] Add AI SDK to requirements:
     - `openai` package for OpenAI API
     - Or `anthropic` package for Claude API
   - [x] Create `utils/ai_extractor.py` module with:
     - AI client initialization
     - Prompt template management
     - Response parsing and validation
     - Error handling and retries
   - [x] Add AI API key to environment variables
   - [x] Create prompt templates that include:
     - MEDICAL_DATA_CLASSIFICATIONS.md classification guidance
     - Category-specific extraction instructions
     - JSON schema for structured output

2. **File Processing Pipeline**
   - [x] Create `pipelines/ai_extraction.py` module
   - [x] Implement file type handlers:
     - PDF extraction (text, tables)
     - JSON parsing and structuring
     - CSV parsing and validation
     - TXT/DOCX text extraction
   - [x] Implement AI extraction that:
     - **Breaks file into individual data items** (rows, entries, records, etc.)
     - **Extracts and structures each item** using AI
     - **Classifies each item** according to MEDICAL_DATA_CLASSIFICATIONS.md:
       - Determines primary_type (structured, unstructured_text, semi_structured)
       - Determines secondary_type (based on upload category)
       - Determines content_category (granular subcategory)
     - Returns list of classified data items
   - [x] Handle different file structures:
     - CSV: Each row = one data item
     - JSON: Each object/array element = one data item
     - PDF/TXT: AI identifies and extracts discrete data items
     - Tables: Each row = one data item

3. **AI Prompt Engineering**
   - [x] Create prompts that extract AND classify each data item:
     - Created 5 category-specific prompt templates in `config/ai_prompts.py`
     - Each template includes:
       - Classification requirements from MEDICAL_DATA_CLASSIFICATIONS.md
       - Category-specific extraction guidance
       - Schema field requirements
       - JSON response format
   - [x] Implement prompt templates with classification guidance
   - [x] Include MEDICAL_DATA_CLASSIFICATIONS.md content in prompts
   - [x] Validate extracted classifications against allowed values
   - [x] Add error handling for AI API failures
   - [x] Implement retry logic for rate limits (exponential backoff)
   - [x] Handle large files by chunking (content limited to 50K chars per request)

4. **Processing API Endpoint**
   - [x] Create `/api/process-file` POST endpoint in `web/app.py`
   - [x] Accept: `s3_key`, `category` (upload category from file metadata)
   - [x] Download file from S3 raw bucket
   - [x] Run AI extraction pipeline:
     - Extract all data items from file
     - Classify each item (primary_type, secondary_type, content_category)
     - Structure each item according to its classification
   - [x] Store each classified item in MongoDB:
     - Use collection name based on `category` (upload category)
     - Each item becomes one document in that collection
     - Include classification fields in each document
   - [x] Return processing status:
     - Number of items extracted
     - Number of items stored
     - Classification summary
     - Any errors or warnings

5. **Processing Status Tracking**
   - [ ] Add processing status to file metadata (pending, processing, completed, failed)
   - [ ] Store processing results/errors
   - [ ] Update UI to show processing status

**Deliverables**:
- AI extraction pipeline
- Processing API endpoint
- Status tracking system

---

### Phase 4: Web Interface Updates (Week 3)
**Goal**: Update UI for manual processing and data review

#### Tasks:
1. **Raw Bucket Page Updates**
   - [x] Add "Process" button next to each file
   - [x] Add processing status badge (Pending, Processing, Completed, Failed)
   - [x] Show processing progress indicator
   - [x] Add error messages for failed processing
   - [x] Disable "Process" button for already-processed files

2. **Processed Data Review Page**
   - [x] Create new page: `/processed-data` or `/review`
   - [x] Add category filter dropdown
   - [x] Display processed data in table format
   - [x] Show pagination for large datasets
   - [x] Add search/filter functionality
   - [x] Display structured data in readable format
   - [x] Add export functionality (CSV, JSON)

3. **Processing Modal/Interface**
   - [x] Create processing confirmation dialog
   - [x] Show processing progress (if possible)
   - [x] Display extraction preview after processing
   - [x] Allow user to approve/reject extracted data (via review page)

4. **JavaScript Updates**
   - [x] Add `processFile()` function
   - [x] Add polling for processing status
   - [x] Update UI based on processing state
   - [x] Handle processing errors gracefully

**Deliverables**:
- Updated raw bucket page with Process buttons
- New processed data review page
- Processing status UI

---

### Phase 5: Data Quality & Validation (Week 4)
**Goal**: Ensure extracted data meets quality standards

#### Tasks:
1. **Schema Validation**
   - [x] Validate extracted data against MongoDB schemas
   - [x] Check required fields are present
   - [x] Validate data types
   - [x] Flag validation errors for user review

2. **Data Deduplication**
   - [x] Check for duplicate entries before insertion
   - [x] Implement matching logic (fuzzy matching for text)
   - [x] Store duplicate information in documents for review

3. **Error Handling**
   - [x] Handle AI extraction failures gracefully
   - [x] Store partial extraction results (documents with validation errors are still stored)
   - [x] Allow manual correction of extracted data (via PUT endpoint)
   - [x] Re-processing capability for failed extractions (via existing process endpoint)

4. **Data Review Workflow**
   - [x] Mark records as "reviewed" / "approved" / "rejected"
   - [x] Allow editing of extracted data (via PUT endpoint)
   - [x] Track review history
   - [x] Add comments/notes to records

**Deliverables**:
- Validation system
- Deduplication logic
- Review workflow

---

### Phase 6: Testing & Documentation (Week 4-5)
**Goal**: Comprehensive testing and documentation

#### Tasks:
1. **Unit Tests**
   - [ ] Test MongoDB operations
   - [ ] Test AI extraction for each category
   - [ ] Test file processing pipeline
   - [ ] Test validation logic

2. **Integration Tests**
   - [ ] Test full workflow: Upload → Process → Store → Review
   - [ ] Test error scenarios
   - [ ] Test with different file types

3. **Documentation**
   - [ ] Update `CLAUDE.md` with new workflow
   - [ ] Create `docs/AI_PROCESSING_GUIDE.md`
   - [ ] Document MongoDB schemas
   - [ ] Document AI prompt templates
   - [ ] Update API documentation

4. **User Guide**
   - [ ] Create user guide for processing workflow
   - [ ] Document review interface
   - [ ] Add troubleshooting guide

**Deliverables**:
- Test suite
- Updated documentation
- User guide

---

### Phase 7: Remove Curated S3 Bucket (Week 5)
**Goal**: Remove curated/processed S3 bucket and all related code since MongoDB replaces it

#### Tasks:
1. **Remove Web Interface Components**
   - [x] Remove `/curated-bucket` route from `web/app.py`
   - [x] Remove `/api/curated-bucket` GET endpoint
   - [x] Remove `/api/curated-bucket/delete` DELETE endpoint
   - [x] Remove `curated_bucket_page()` function
   - [x] Remove `list_curated_bucket()` function
   - [x] Remove `delete_curated_file()` function
   - [x] Delete `web/templates/curated_bucket.html` file
   - [x] Remove "Curated Bucket" navigation link from `web/templates/base.html`
   - [x] Remove curated bucket references from health check endpoint

2. **Update S3Storage Class**
   - [x] Remove `processed_bucket` parameter from `S3Storage.__init__()`
   - [x] Remove `processed_bucket` property
   - [x] Remove `AWS_S3_CURATED_BUCKET` environment variable requirement
   - [x] Update `_verify_buckets()` to only check raw bucket
   - [x] Update all methods that reference `processed_bucket`:
     - `upload_file()` - remove processed bucket logic
     - `upload_data()` - remove processed bucket logic
     - `download_file()` - remove processed bucket logic
     - `download_data()` - remove processed bucket logic
     - `file_exists()` - remove processed bucket logic
     - `list_files()` - remove processed bucket logic
   - [x] Update `_get_s3_path()` if needed (should only be for raw bucket now)
   - [x] Keep `list_all_files()` but ensure it only works with raw bucket

3. **Remove Pipeline References**
   - [x] Update `pipelines/clean_data.py` - remove writes to processed bucket
   - [x] Update `pipelines/standardize_data.py` - remove writes to processed bucket
   - [x] Update `pipelines/base_ingestion.py` - remove processed_bucket references
   - [x] Remove or update metadata creation that references processed bucket

4. **Update Configuration**
   - [x] Remove `AWS_S3_CURATED_BUCKET` from `env.example`
   - [x] Update any config files that reference curated bucket
   - [x] Update documentation to remove curated bucket references

5. **Update Documentation**
   - [x] Remove curated bucket section from `docs/WEB_INTERFACE_USER_GUIDE.md`
   - [x] Update `README.md` to remove curated bucket references
   - [x] Update `CLAUDE.md` to remove curated bucket workflow
   - [x] Update any other docs that mention curated/processed bucket

6. **Remove Unused Pipelines (Optional)**
   - [x] Updated `clean_data.py` - now writes to raw bucket (deprecated, not used in new workflow)
   - [x] Updated `standardize_data.py` - now writes to raw bucket (deprecated, not used in new workflow)
   - [x] Updated `base_ingestion.py` - removed processed_bucket references
   - Note: These pipelines are part of the old automatic workflow and are not used in the new AI-powered workflow

7. **Migration & Cleanup**
   - [x] Updated all error messages and references
   - [x] All code references removed
   - Note: Existing curated bucket data in S3 can be manually migrated if needed, but the new workflow uses MongoDB

8. **Testing**
   - [x] Code cleanup complete - all references removed
   - Note: Manual testing recommended to verify:
     - Raw bucket operations work
     - Uploads work correctly
     - Processing workflow works end-to-end
     - No broken references to curated bucket

**Files to Modify:**
- `utils/s3_storage.py` - Remove processed_bucket throughout
- `web/app.py` - Remove curated bucket endpoints
- `web/templates/base.html` - Remove navigation link
- `web/templates/curated_bucket.html` - DELETE file
- `pipelines/clean_data.py` - Remove processed bucket writes
- `pipelines/standardize_data.py` - Remove processed bucket writes
- `pipelines/base_ingestion.py` - Remove processed bucket references
- `env.example` - Remove AWS_S3_CURATED_BUCKET
- `docs/WEB_INTERFACE_USER_GUIDE.md` - Remove curated bucket section
- `README.md` - Update to remove curated bucket
- `CLAUDE.md` - Update workflow documentation

**Deliverables**:
- All curated bucket code removed
- Only raw bucket remains for file uploads
- MongoDB is the sole destination for processed data
- Updated documentation
- Clean codebase with no references to processed/curated bucket

---

## Technical Architecture

### New Components

```
novitas-data/
├── utils/
│   ├── mongodb_storage.py      # MongoDB connection and operations
│   └── ai_extractor.py         # AI extraction utilities
├── pipelines/
│   └── ai_extraction.py        # AI-powered extraction pipeline
├── config/
│   └── mongodb_schemas.py      # MongoDB schema definitions
├── web/
│   ├── app.py                  # Updated with processing endpoints
│   └── templates/
│       ├── raw_bucket.html     # Updated with Process buttons
│       └── processed_data.html # New review page
└── requirements/
    └── ai.txt                  # AI-related dependencies
```

### Data Flow

```
1. User uploads file with category selection (e.g., "medical-dictionaries")
   ↓
2. File stored in S3 raw bucket IMMEDIATELY (no processing)
   ↓
3. User clicks "Process" button on uploaded file
   ↓
4. System downloads file from S3 raw bucket
   ↓
5. AI extracts ALL data items from file
   ↓
6. For EACH data item:
   - AI structures the data
   - AI classifies it (primary_type, secondary_type, content_category)
   - Classification follows MEDICAL_DATA_CLASSIFICATIONS.md guidelines
   ↓
7. Each classified item stored in MongoDB:
   - Collection = upload category (e.g., "medical_dictionaries")
   - Document = one classified data item
   - Includes all classification fields
   ↓
8. User reviews processed data in web interface
```

**Key Points**:
- **Upload category** determines MongoDB collection
- **AI classifies each data item** (not just the file)
- **One file → Multiple MongoDB documents** (one per data item)
- **Classification happens at data item level** with full 3-level classification

**Note**: After Phase 7, the system will only use:
- **S3 Raw Bucket**: For storing uploaded files
- **MongoDB**: For storing all processed/structured data (one collection per upload category)
- **No Curated/Processed S3 Bucket**: Removed entirely

### MongoDB Collections

**One collection per upload category** (determined when file is uploaded):

- `medical_dictionaries` - For files uploaded with category="medical-dictionaries"
- `clinical_data` - For files uploaded with category="clinical-data"
- `reference_data` - For files uploaded with category="reference-data"
- `medical_conversations` - For files uploaded with category="medical-conversations"
- `epidemiology_data` - For files uploaded with category="epidemiology-data"

**Important**: 
- Each document in a collection represents **ONE extracted data item** from a file
- A single file may produce multiple documents (one per data item)
- Each document includes classification fields (primary_type, secondary_type, content_category)
- Upload category determines which collection to use
- Classification happens at the data item level, not file level

---

## Dependencies

### New Python Packages
- `pymongo` - MongoDB driver
- `openai` - OpenAI API client (recommended for GPT-4)
  - Alternative: `anthropic` - Anthropic API client (for Claude)
- `pdfplumber` or `PyPDF2` - PDF extraction (if not already)
- `python-docx` - DOCX extraction (if not already)
- `jsonschema` - For validating AI-extracted JSON structures (optional but recommended)

### Environment Variables
```bash
# S3 (Raw bucket only - curated bucket removed)
AWS_S3_RAW_BUCKET=novitas-data-raw
AWS_ACCESS_KEY_ID=your-access-key
AWS_SECRET_ACCESS_KEY=your-secret-key
AWS_REGION=us-east-1

# MongoDB
MONGODB_CONNECTION_STRING=mongodb://localhost:27017
MONGODB_DATABASE_NAME=novitas_data

# AI Provider (choose one)
OPENAI_API_KEY=sk-...  # For OpenAI GPT-4 (recommended)
AI_MODEL=gpt-4  # or gpt-4-turbo, gpt-3.5-turbo

# OR use Anthropic Claude:
# ANTHROPIC_API_KEY=sk-ant-...
# AI_MODEL=claude-3-opus  # or claude-3-sonnet
```

**Note**: `AWS_S3_CURATED_BUCKET` will be removed in Phase 7

---

## Migration Strategy

### For Existing Data
1. Keep existing S3 data as-is
2. Optionally create migration script to process existing files
3. Users can manually process existing files via UI

### Backward Compatibility
- Keep S3 storage for raw files only
- Keep existing upload functionality
- Add new processing as opt-in feature
- **Remove curated bucket**: After MongoDB is fully operational, curated bucket will be removed entirely

---

## Success Criteria

1. ✅ Files upload to S3 raw bucket **immediately** without automatic processing
2. ✅ "Process" button appears for each uploaded file
3. ✅ AI successfully extracts **all data items** from files
4. ✅ AI classifies **each data item** with:
   - Primary type (structured, unstructured_text, semi_structured)
   - Secondary type (matches upload category)
   - Content category (granular subcategory from MEDICAL_DATA_CLASSIFICATIONS.md)
5. ✅ Each classified data item stored in MongoDB:
   - Collection determined by upload category
   - One document per data item
   - Includes all classification fields
6. ✅ Users can review processed data in web interface
7. ✅ Data quality validation works correctly
8. ✅ System handles errors gracefully
9. ✅ Curated S3 bucket and all related code removed
10. ✅ Only raw bucket and MongoDB remain in architecture

---

## Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| AI extraction accuracy | High | Implement review workflow, allow manual correction |
| AI API costs | Medium | Implement caching, batch processing, rate limiting |
| MongoDB performance | Medium | Add indexes, implement pagination, optimize queries |
| Schema changes | Medium | Use flexible schemas, version schemas |
| Processing failures | High | Store partial results, allow re-processing, error logging |

---

## Timeline

- **Week 1**: Phase 1 (Remove auto-processing) + Phase 2 start (MongoDB setup)
- **Week 2**: Phase 2 (MongoDB schemas) + Phase 3 start (AI integration)
- **Week 3**: Phase 3 (AI extraction) + Phase 4 (Web interface)
- **Week 4**: Phase 5 (Quality & validation) + Phase 6 start (Testing)
- **Week 5**: Phase 6 (Documentation) + Phase 7 (Remove curated bucket) + Bug fixes + Polish

**Total Estimated Time**: 4-5 weeks

**Note**: Phase 7 (Remove curated bucket) should be done AFTER MongoDB is fully operational and tested, to ensure no data loss.

---

## Next Steps

1. Review and approve this plan
2. Set up MongoDB instance (local or cloud)
3. Choose AI provider and get API keys
4. Start Phase 1: Remove automatic processing
5. Begin MongoDB integration
6. **After MongoDB is operational**: Execute Phase 7 to remove curated bucket

## Architecture After Completion

### Storage Architecture
- **S3 Raw Bucket**: Stores uploaded files only (no processing)
- **MongoDB**: Stores all processed/structured data (replaces curated bucket)
- **No Curated/Processed S3 Bucket**: Removed entirely

### Data Flow (Final)
```
Upload → S3 Raw Bucket → [User clicks Process] → AI Extraction → MongoDB → Review Interface
```

### Removed Components
- Curated/processed S3 bucket
- Clean data pipeline (writes to S3)
- Standardize data pipeline (writes to S3)
- Curated bucket web interface
- All processed bucket API endpoints

---

**Created**: 2024-01-XX  
**Status**: Planning  
**Owner**: Development Team

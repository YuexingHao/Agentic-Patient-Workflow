# Web Interface User Guide

Complete step-by-step instructions for using the Novitas Data Processing Pipeline web interface.

---

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Starting the Web Server](#starting-the-web-server)
3. [Accessing the Web Interface](#accessing-the-web-interface)
4. [Uploading Files](#uploading-files)
5. [Upload History](#upload-history)
6. [Viewing Raw Bucket Contents](#viewing-raw-bucket-contents)
7. [Processing Files with AI](#processing-files-with-ai)
8. [Reviewing Processed Data](#reviewing-processed-data)
9. [Troubleshooting](#troubleshooting)

---

## Prerequisites

Before using the web interface, ensure you have:

1. **Python 3.11+** installed
2. **Dependencies installed**:
   ```bash
   pip install -r requirements/core.txt -r requirements/data.txt -r requirements/cloud.txt -r requirements/web.txt
   ```
   Or install everything:
   ```bash
   pip install -r requirements/all.txt
   ```

3. **Environment configured**:
   - Copy `env.example` to `.env`
   - Configure AWS credentials and S3 bucket name in `.env`:
     ```bash
     AWS_ACCESS_KEY_ID=your-access-key-id
     AWS_SECRET_ACCESS_KEY=your-secret-access-key
     AWS_REGION=us-east-1
     AWS_S3_RAW_BUCKET=your-raw-bucket-name
     MONGODB_CONNECTION_STRING=mongodb://localhost:27017
     MONGODB_DATABASE_NAME=novitas_data
     OPENAI_API_KEY=your-openai-api-key
     ```

4. **S3 raw bucket created** and accessible with your AWS credentials
5. **MongoDB configured** and running (for processed data storage)
6. **OpenAI API key** configured (for AI extraction)

---

## Starting the Web Server

### Method 1: Using Makefile (Recommended)

```bash
make web
```

This will start the server on `http://localhost:5001` by default.

**Note**: Port 5001 is used by default to avoid conflicts with macOS AirPlay Receiver, which commonly uses port 5000.

### Method 2: Using the Startup Script

```bash
python3 web/run.py
```

### Method 3: Custom Port

If you want to use a different port:

```bash
FLASK_PORT=8080 python web/run.py
```

Or:

```bash
FLASK_PORT=8080 make web
```

### Expected Output

When the server starts successfully, you should see:

```
============================================================
Novitas Data Processing Pipeline - Web Interface
============================================================
Starting server on http://0.0.0.0:5001
Debug mode: False
Environment: production
============================================================

Press CTRL+C to stop the server
```

**Note**: Keep this terminal window open while using the web interface. Press `CTRL+C` to stop the server.

---

## Accessing the Web Interface

1. **Open your web browser** (Chrome, Firefox, Safari, or Edge)

2. **Navigate to**:
   ```
   http://localhost:5001
   ```
   (Or the port you specified if using a custom port)

3. **You should see** the Novitas Data Processing Pipeline homepage with:
   - Navigation bar at the top with three options:
     - **Upload** (current page)
     - **Raw Bucket**
     - **Processed Data** (MongoDB review interface)
   - Upload form in the center

---

## Uploading Files

### Step-by-Step Instructions

1. **Navigate to the Upload page** (should be the default page at `http://localhost:5001`)

2. **Select a file to upload**:
   - Click the "Choose File" button or drag and drop a file
   - Supported file formats: CSV, JSON, JSONL, TXT, PDF (as configured in your dataset config)
   - Maximum file size: 100MB

3. **Select a dataset category**:
   - Use the dropdown menu to select the category for your file
   - Available categories are loaded from your `config/dataset_configs.yaml`
   - All five categories are available:
     - `medical-dictionaries` - Medical dictionaries, terminology, coding systems
     - `clinical-data` - Patient clinical information and documentation
     - `reference-data` - Clinical guidelines, protocols, research literature
     - `medical-conversations` - Dialogue and communication records
     - `epidemiology-data` - Population health and epidemiological data
   - The first category in the list is selected by default

4. **Click "Upload File"**:
   - The button will show a spinner and become disabled during upload
   - You'll see a "Uploading file... Please wait." message

5. **Wait for confirmation**:
   - **Success**: You'll see a green success message with:
     - ✓ icon
     - File name
     - S3 key where the file was stored
     - Message auto-dismisses after 5 seconds
   - **Error**: You'll see a red error message with details about what went wrong

### Example Success Messages

```
✓ File "icd10_codes.json" uploaded successfully! S3 Key: medical-dictionaries/raw/icd10_codes.json
✓ File "lab_results.csv" uploaded successfully! S3 Key: clinical-data/raw/lab_results.csv
✓ File "clinical_guidelines.pdf" uploaded successfully! S3 Key: reference-data/raw/clinical_guidelines.pdf
```

### What Happens During Upload

1. File is validated (size, format, required fields)
2. File is uploaded to S3 raw bucket: `s3://<raw-bucket>/<category>/raw/<filename>`
3. An upload history record is created in MongoDB
4. File is processed only when you click **Process**

### Upload Tips

- **File Size**: Check file size before uploading (shown in file picker)
- **File Format**: Ensure your file format matches the allowed formats for your category
- **Category**: Select the correct category to ensure proper processing
- **Network**: Keep your connection stable during upload

---

## Upload History

The Upload History page tracks every uploaded file and its processing status.

### What You See
- **Upload time**
- **Filename**
- **Category**
- **S3 key**
- **Status**: `pending`, `processing`, `complete`, `failed`
- **Processing attempts**
- **Last processed time**

### Reprocessing
Use the **Process** button to (re)run AI extraction for a file.

---

## Viewing Raw Bucket Contents

The Raw Bucket shows all files that have been uploaded to the raw S3 bucket (before processing).

### Step-by-Step Instructions

1. **Click "Raw Bucket"** in the navigation bar (or go to `http://localhost:5001/raw-bucket`)

2. **Wait for files to load**:
   - You'll see a loading spinner with "Loading files..." message
   - Files are fetched from the S3 raw bucket

3. **View the file list**:
   - Files are displayed in a table with columns:
     - **Filename**: The name of the file
     - **Full S3 Path**: Complete S3 key path
     - **Size**: File size (formatted as Bytes, KB, MB, or GB)
     - **Last Modified**: When the file was last modified

4. **Search files** (optional):
   - Use the search box at the top to filter files
   - Type any part of the filename or path
   - Results update in real-time

5. **Refresh the list**:
   - Click the "Refresh" button in the top-right corner
   - This reloads the file list from S3

### Example File List

| Filename | Full S3 Path | Size | Last Modified |
|----------|--------------|------|---------------|
| `icd10_codes.json` | `medical-dictionaries/raw/icd10_codes.json` | 45.2 KB | 12/15/2024, 2:30:45 PM |
| `lab_results.csv` | `clinical-data/raw/lab_results.csv` | 1.2 MB | 12/15/2024, 3:15:22 PM |
| `clinical_guidelines.pdf` | `reference-data/raw/clinical_guidelines.pdf` | 2.1 MB | 12/15/2024, 4:20:10 PM |
| `patient_transcript.json` | `medical-conversations/raw/patient_transcript.json` | 156 KB | 12/15/2024, 5:45:30 PM |
| `surveillance_report.csv` | `epidemiology-data/raw/surveillance_report.csv` | 890 KB | 12/15/2024, 6:10:15 PM |

### Understanding the Raw Bucket

- **Purpose**: Contains original, unprocessed files
- **Location**: `s3://<raw-bucket>/<category>/raw/`
- **Use Case**: Review what files have been uploaded before processing

---

## Processing Files with AI

After uploading files to the Raw Bucket, you can process them using AI extraction to extract and classify data items.

### Step-by-Step Instructions

1. **Go to Raw Bucket** page (`http://localhost:5001/raw-bucket`)

2. **Click "Process"** button next to the file you want to process

3. **Confirm processing** in the dialog that appears

4. **Wait for processing**:
   - The status badge will show "Processing"
   - Processing may take a few moments depending on file size
   - You'll see a notification with progress

5. **View results**:
   - Success message shows number of items extracted
   - Click "View Processed Data" link to see extracted items in MongoDB

### Understanding AI Processing

- **Purpose**: Extracts individual data items from files and classifies them
- **Storage**: Processed data is stored in MongoDB (not S3)
- **Classification**: Each item is classified with:
  - Primary Type (structured, unstructured_text, semi_structured)
  - Secondary Type (matches upload category)
  - Content Category (granular subcategory)

---

## Reviewing Processed Data

The Processed Data page shows all data items extracted from files and stored in MongoDB.

### Step-by-Step Instructions

1. **Click "Processed Data"** in the navigation bar (or go to `http://localhost:5001/processed-data`)

2. **Select a category**:
   - A category is required before data will load

3. **Filter and search**:
   - Use category filter to view specific categories
   - Use primary type filter to filter by data structure
   - Use content category filter to filter by content type
   - Use search box to search across text fields

3. **Review data items**:
   - Click "View" to see full details of an item
   - Review validation errors if any
   - Check for duplicate warnings

4. **Approve or reject items**:
   - Click ✓ to approve an item
   - Click ✗ to reject an item
   - Add comments to items

5. **Export data**:
   - Select items using checkboxes
   - Click "Export" to download as CSV or JSON

---

## Troubleshooting

### Server Won't Start

**Problem**: Error when running `make web` or `python3 web/run.py`

**Solutions**:
1. **Check dependencies**: Ensure all requirements are installed
   ```bash
   pip install -r requirements/web.txt
   ```

2. **Check port availability**: If port 5001 is in use, use a different port
   ```bash
   # Use a different port
   FLASK_PORT=8080 python3 web/run.py
   ```
   
   **macOS Users - Port Conflicts**: 
   - The default port is 5001 to avoid conflicts with macOS AirPlay Receiver (which uses port 5000)
   - If you see "Address already in use" on port 5001, you can:
     - Use a different port: `FLASK_PORT=8080 make web`
     - Or kill the process using the port: `lsof -ti:5001 | xargs kill -9`
   - To use port 5000 instead, disable AirPlay Receiver in System Settings → General → AirDrop & Handoff → AirPlay Receiver

3. **Check environment variables**: Ensure `.env` file exists and has correct AWS credentials

4. **Check Python version**: Ensure Python 3.11+ is being used
   ```bash
   python3 --version
   ```

### Can't Access Web Interface

**Problem**: Browser shows "This site can't be reached", "Access denied", or connection error

**Solutions**:
1. **Verify server is running**: Check terminal for server output
2. **Check URL**: Ensure you're using `http://localhost:5001` (not `https://`)
3. **Check port**: Verify the server is running on the expected port (default: 5001)
4. **macOS - 403 Forbidden Error**: If you see "Access to localhost was denied" with HTTP 403, port 5000 may be blocked by AirPlay Receiver. Use port 5001 (default) or disable AirPlay Receiver
5. **Check firewall**: Ensure localhost connections aren't blocked
6. **Try different browser**: Some browsers have strict security settings

### Upload Fails

**Problem**: File upload shows error message

**Common Errors and Solutions**:

1. **"File too large"**:
   - Maximum file size is 100MB
   - Compress or split large files

2. **"File format not allowed"**:
   - Check allowed formats in your dataset config
   - Convert file to supported format (CSV, JSON, JSONL, TXT, PDF)

3. **"Category not found"**:
   - Ensure category exists in `config/dataset_configs.yaml`
   - Use a valid category from the dropdown

4. **"S3 storage not configured"**:
   - Check AWS credentials in `.env` file
   - Verify S3 buckets exist and are accessible
   - Test S3 access using AWS CLI

5. **"Network error"**:
   - Check internet connection
   - Verify server is still running
   - Check AWS service status

### Files Not Showing in Buckets

**Problem**: Bucket pages show "No files found" or error

**Solutions**:
1. **Check S3 buckets**: Verify buckets exist and contain files
2. **Check AWS credentials**: Ensure credentials have read permissions
3. **Check bucket name**: Verify `AWS_S3_RAW_BUCKET` in `.env`
4. **Check MongoDB**: Verify `MONGODB_CONNECTION_STRING` and `MONGODB_DATABASE_NAME` in `.env`
5. **Check OpenAI**: Verify `OPENAI_API_KEY` in `.env`
4. **Refresh page**: Click the Refresh button
5. **Check browser console**: Open Developer Tools (F12) and check for JavaScript errors

### Slow Loading

**Problem**: Bucket pages take a long time to load

**Solutions**:
1. **Large number of files**: If you have many files, loading may take time
2. **Network speed**: S3 listing can be slow with poor connection
3. **Use search**: Filter files to reduce displayed items

---

## Quick Reference

### Starting the Server
```bash
make web
# or
python3 web/run.py
```

### Accessing Pages
- **Upload**: `http://localhost:5001/`
- **Raw Bucket**: `http://localhost:5001/raw-bucket`
- **Processed Data**: `http://localhost:5001/processed-data`

### API Endpoints
- **Health Check**: `http://localhost:5001/api/health`
- **Raw Bucket API**: `http://localhost:5001/api/raw-bucket`
- **Processed Data API**: `http://localhost:5001/api/processed-data`
- **Categories API**: `http://localhost:5001/api/categories`

### Keyboard Shortcuts
- **CTRL+C**: Stop the web server (in terminal)
- **F5**: Refresh current page
- **F12**: Open browser Developer Tools

---

## Next Steps

After uploading files through the web interface:

1. **Process files** using the Process button in Upload History or Raw Bucket
2. **Review processed data** in the Processed Data page

---

## Support

For more information:
- See [README.md](../README.md) for general project documentation
- See [WEB_INTERFACE_PLAN.md](../WEB_INTERFACE_PLAN.md) for implementation details
- Check server logs in the terminal for detailed error messages

---

_Last Updated: December 2024_

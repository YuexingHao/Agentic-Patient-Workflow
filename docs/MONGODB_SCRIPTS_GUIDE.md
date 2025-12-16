# MongoDB Scripts Guide

This guide explains how to use the MongoDB setup, verification, and management scripts.

## Overview

The following scripts have been created to manage MongoDB collections:

1. **mongodb_setup.py** - Initialize collections with schema validation
2. **mongodb_verify.py** - Verify collections match expected schemas
3. **mongodb_manager.py** - Database management (stats, backup, restore, clean, indexes)
4. **mongodb_repair.py** - Check and repair collections

## Quick Start

### 1. Setup Collections

First, initialize all MongoDB collections with schema validation:

```bash
# Using Makefile
make mongodb-setup

# Or directly
python scripts/mongodb_setup.py
```

This will:
- Create all 5 required collections if they don't exist
- Apply JSON Schema validation to each collection
- Create indexes for optimal query performance

### 2. Verify Collections

Verify that collections are set up correctly:

```bash
# Using Makefile
make mongodb-verify

# Or directly
python scripts/mongodb_verify.py
```

To verify a specific collection:

```bash
python scripts/mongodb_verify.py --collection clinical_data
```

To automatically fix issues found:

```bash
python scripts/mongodb_verify.py --fix
```

### 3. View Statistics

Get database statistics:

```bash
# Using Makefile
make mongodb-stats

# Or directly
python scripts/mongodb_manager.py stats
```

Get stats for a specific collection:

```bash
python scripts/mongodb_manager.py stats --collection medical_dictionaries
```

### 4. Backup Database

Backup the entire database:

```bash
# Using Makefile
make mongodb-backup output=backup.json

# Or directly
python scripts/mongodb_manager.py backup --output backup.json
```

Backup with compression:

```bash
python scripts/mongodb_manager.py backup --output backup.json --compress
```

Backup a specific collection:

```bash
python scripts/mongodb_manager.py backup --output backup.json --collection clinical_data
```

### 5. Restore Database

Restore from a backup:

```bash
python scripts/mongodb_manager.py restore --input backup.json
```

Restore a specific collection:

```bash
python scripts/mongodb_manager.py restore --input backup.json --collection clinical_data
```

Drop existing collections before restore:

```bash
python scripts/mongodb_manager.py restore --input backup.json --drop-existing
```

### 6. Check and Repair Collections

Check for issues in collections:

```bash
# Using Makefile
make mongodb-repair

# Or directly
python scripts/mongodb_repair.py --check
```

Repair issues found:

```bash
python scripts/mongodb_repair.py --repair
```

Dry run (see what would be repaired):

```bash
python scripts/mongodb_repair.py --check --dry-run
```

## Script Details

### mongodb_setup.py

**Purpose:** Initialize MongoDB collections with schema validation and indexes.

**Usage:**
```bash
python scripts/mongodb_setup.py [OPTIONS]
```

**Options:**
- `--collection COLLECTION` - Setup specific collection(s) (can be used multiple times)
- `--dry-run` - Show what would be done without making changes
- `--verbose` - Enable verbose logging

**Examples:**
```bash
# Setup all collections
python scripts/mongodb_setup.py

# Setup specific collection
python scripts/mongodb_setup.py --collection medical_dictionaries

# Dry run
python scripts/mongodb_setup.py --dry-run
```

### mongodb_verify.py

**Purpose:** Verify that collections exist, have schema validation, and match expected schemas.

**Usage:**
```bash
python scripts/mongodb_verify.py [OPTIONS]
```

**Options:**
- `--collection COLLECTION` - Verify specific collection(s) (can be used multiple times)
- `--fix` - Attempt to fix issues found
- `--verbose` - Enable verbose logging

**Examples:**
```bash
# Verify all collections
python scripts/mongodb_verify.py

# Verify specific collection
python scripts/mongodb_verify.py --collection clinical_data

# Verify and fix issues
python scripts/mongodb_verify.py --fix
```

### mongodb_manager.py

**Purpose:** Comprehensive database management utility.

**Commands:**
- `stats` - Display database statistics
- `backup` - Backup database to JSON file
- `restore` - Restore database from backup
- `clean` - Clean collections (delete documents or drop collections)
- `index` - Manage indexes

**Usage:**
```bash
python scripts/mongodb_manager.py COMMAND [OPTIONS]
```

**Examples:**

**Stats:**
```bash
python scripts/mongodb_manager.py stats
python scripts/mongodb_manager.py stats --collection medical_dictionaries
```

**Backup:**
```bash
python scripts/mongodb_manager.py backup --output backup.json
python scripts/mongodb_manager.py backup --output backup.json --compress
python scripts/mongodb_manager.py backup --output backup.json --collection clinical_data
```

**Restore:**
```bash
python scripts/mongodb_manager.py restore --input backup.json
python scripts/mongodb_manager.py restore --input backup.json --collection clinical_data
python scripts/mongodb_manager.py restore --input backup.json --drop-existing
```

**Clean:**
```bash
# Delete all documents from a collection (with confirmation)
python scripts/mongodb_manager.py clean --collection test_collection

# Delete documents matching a query
python scripts/mongodb_manager.py clean --collection test_collection --query '{"metadata.test": true}'

# Drop a collection
python scripts/mongodb_manager.py clean --collection test_collection --drop

# Skip confirmation
python scripts/mongodb_manager.py clean --collection test_collection --drop --confirm
```

**Index:**
```bash
# List indexes
python scripts/mongodb_manager.py index --action list

# Create missing indexes
python scripts/mongodb_manager.py index --action create

# Rebuild indexes
python scripts/mongodb_manager.py index --action rebuild

# For specific collection
python scripts/mongodb_manager.py index --collection clinical_data --action list
```

### mongodb_repair.py

**Purpose:** Check and repair documents that don't match the expected schema.

**Usage:**
```bash
python scripts/mongodb_repair.py [OPTIONS]
```

**Options:**
- `--collection COLLECTION` - Repair specific collection
- `--check` - Only check for issues, don't repair
- `--repair` - Repair issues found
- `--dry-run` - Show what would be repaired without making changes
- `--limit N` - Limit number of documents to check
- `--verbose` - Enable verbose logging

**Examples:**
```bash
# Check all collections
python scripts/mongodb_repair.py --check

# Check specific collection
python scripts/mongodb_repair.py --check --collection clinical_data

# Repair issues
python scripts/mongodb_repair.py --repair

# Dry run
python scripts/mongodb_repair.py --check --dry-run

# Check limited number of documents
python scripts/mongodb_repair.py --check --limit 100
```

## Makefile Targets

For convenience, the following Makefile targets are available:

```bash
# Setup collections
make mongodb-setup

# Verify collections
make mongodb-verify

# View statistics
make mongodb-stats

# Backup database
make mongodb-backup output=backup.json

# Check collections
make mongodb-repair
```

## Collections

The following collections are created:

1. **medical_dictionaries** - For medical codes and terminology
2. **clinical_data** - For patient clinical data
3. **reference_data** - For guidelines, protocols, research
4. **medical_conversations** - For dialogue and transcripts
5. **epidemiology_data** - For surveillance and statistics

## Schema Validation

Each collection has MongoDB JSON Schema validation that enforces:

- Required fields: `source_file`, `upload_category`, `primary_type`, `secondary_type`, `content_category`, `metadata`
- Valid enum values for `primary_type`, `secondary_type`, `content_category`
- Correct field types
- Nested metadata structure

## Indexes

Each collection has indexes on:

- `source_file` - For quick lookups by source file
- `upload_category` - For filtering by category
- `primary_type` - For filtering by primary type
- `secondary_type` - For filtering by secondary type
- `content_category` - For filtering by content category
- `metadata.processed_at` - For date range queries
- Compound index: `(upload_category, content_category)` - For common queries

## Troubleshooting

### Connection Errors

If you get connection errors, check:

1. MongoDB is running:
   ```bash
   # macOS
   brew services list
   
   # Linux
   sudo systemctl status mongod
   ```

2. Connection string in `.env`:
   ```bash
   MONGODB_CONNECTION_STRING=mongodb://localhost:27017
   MONGODB_DATABASE_NAME=novitas_data
   ```

### Schema Validation Errors

If documents fail schema validation:

1. Check the document structure matches the schema
2. Use `mongodb_repair.py` to identify and fix issues
3. Review the schema definitions in `config/mongodb_schemas.py`

### Permission Errors

If you get permission errors:

1. Ensure MongoDB user has read/write permissions
2. Check database name is correct
3. For MongoDB Atlas, verify network access is configured

## Next Steps

After setting up collections:

1. Verify collections are set up correctly: `make mongodb-verify`
2. Check database statistics: `make mongodb-stats`
3. Start uploading and processing files
4. Monitor collections as data is added

## Additional Resources

- [Schema Definitions](../config/mongodb_schemas.py) - Python schema definitions used by these scripts
- [Medical Data Classifications](MEDICAL_DATA_CLASSIFICATIONS.md) - Conceptual classification schema that the MongoDB collections implement

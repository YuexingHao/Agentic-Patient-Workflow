# DVC (Data Version Control) Explanation

## **What `dvc init` Does:**

### **1. Creates DVC Configuration**

- Creates a `.dvc/` directory in your project root
- Initializes a `.dvc/config` file with basic settings
- Sets up DVC's internal structure

### **2. Integrates with Git**

- Adds `.dvc/` to your `.gitignore` (so DVC metadata is tracked, but cached data isn't)
- Creates `.dvc/.gitignore` to ignore DVC's internal cache files
- Sets up the connection between Git and DVC

### **3. Creates Initial Files**

```
.dvc/
├── config          # DVC configuration
├── .gitignore      # DVC-specific gitignore
└── cache/          # Local cache for data files (gitignored)
```

## **Why You Need It:**

### **Without DVC:**

- Large data files would bloat your Git repository
- Git isn't designed for large binary files
- No way to version control your datasets

### **With DVC:**

- Data files are stored separately (S3, GCS, etc.)
- Only metadata is tracked in Git
- You can version control your data like code

## **Example Workflow:**

```bash
# 1. Initialize DVC
dvc init

# 2. Add a large data file
dvc add data/symptom-data/raw/large_dataset.csv

# 3. This creates:
# - data/symptom-data/raw/large_dataset.csv.dvc (tracked in Git)
# - .dvc/cache/... (local cache, not in Git)

# 4. Commit the metadata
git add data/symptom-data/raw/large_dataset.csv.dvc
git commit -m "Add symptom dataset"

# 5. Push data to remote storage
dvc push
```

## **What Happens When You Run `dvc init`:**

```bash
$ dvc init
Initialized DVC repository.

You can now commit the changes to git.

+---------------------------------------------------------------------+
|                                                                     |
|        DVC has enabled anonymous aggregate usage analytics.         |
|     Read the analytics documentation (and how to opt-out) here:     |
|             <https://dvc.org/doc/user-guide/analytics>              |
|                                                                     |
+---------------------------------------------------------------------+

|                                                                     |
|      What's next?                                                   |
|      - Check out the documentation: <https://dvc.org/doc>          |
|      - Get help and share ideas: <https://dvc.org/chat>            |
|      - Star us on GitHub: <https://github.com/iterative/dvc>       |
|                                                                     |
+---------------------------------------------------------------------+
```

## **After `dvc init`, You Can:**

1. **Add data files**: `dvc add data/file.csv`
2. **Track data versions**: `dvc add` creates `.dvc` files
3. **Push/pull data**: `dvc push` / `dvc pull`
4. **Run pipelines**: `dvc repro` (uses your `dvc.yaml`)
5. **Check status**: `dvc status`

## **In Your Project Context:**

Since you have a `dvc.yaml` file with pipeline stages, `dvc init` is essential because:

- Your pipeline stages reference data files
- DVC needs to track those data files
- The pipeline can't run without DVC being initialized

So when you run `make install`, it calls `dvc init` to set up the data versioning system that your entire pipeline depends on.

## **Key DVC Commands:**

```bash
# Initialize DVC
dvc init

# Add data files to tracking
dvc add data/file.csv

# Push data to remote storage
dvc push

# Pull data from remote storage
dvc pull

# Run pipeline stages
dvc repro

# Check status of data files
dvc status

# List tracked files
dvc list .

# Remove tracking from file
dvc remove data/file.csv
```

## **DVC vs Git:**

| Aspect          | Git                        | DVC                         |
| --------------- | -------------------------- | --------------------------- |
| **Purpose**     | Version control for code   | Version control for data    |
| **File Types**  | Text files, small binaries | Large data files, models    |
| **Storage**     | Repository itself          | Remote storage (S3, GCS)    |
| **Metadata**    | Tracks file content        | Tracks file metadata + hash |
| **Integration** | Standalone                 | Works with Git              |

## **DVC Configuration:**

After `dvc init`, you'll need to configure remote storage:

```bash
# Add S3 remote
dvc remote add -d myremote s3://your-bucket-name

# Add Google Cloud Storage remote
dvc remote add -d myremote gs://your-bucket-name

# Add Azure Blob Storage remote
dvc remote add -d myremote azure://your-container-name
```

## **Benefits in ML Projects:**

1. **Reproducibility**: Exact same data versions for experiments
2. **Collaboration**: Team members can share data without Git bloat
3. **Storage Efficiency**: Only metadata in Git, data in cloud storage
4. **Pipeline Integration**: DVC pipelines can depend on data files
5. **Version Control**: Track data changes like code changes

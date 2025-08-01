# Tutorial: Adding Data to Your Novitas Model-Ops Repository

## **Step 1: Understand the Data Architecture**

Your repository is designed to handle **multiple healthcare data categories**:

- **medication-info** - Drug information, dosages, interactions
- **symptom-data** - Patient symptoms, ICD codes, clinical guidelines
- **provider-directory** - Doctor/hospital information, specialties, ratings
- **epidemiology** - Public health data, disease patterns, statistics

Each category follows the same pipeline: **Ingest → Clean → Embed → Split → Train**

## **Step 2: Choose Your Data Sources**

### **Free/Public Sources:**

- **Medication Data**: FDA drug database, RxNorm, DrugBank
- **Symptom Data**: ICD-10 codes, PubMed abstracts, clinical guidelines
- **Provider Data**: CMS provider data, NPI registry
- **Epidemiology**: CDC data, WHO statistics, public health reports

### **Proprietary Sources:**

- **Medical Literature**: UpToDate, ClinicalKey, medical journals
- **EHR Data**: De-identified patient records (requires HIPAA compliance)
- **Insurance Claims**: Anonymized claims data
- **Clinical Trials**: Trial results and protocols

## **Step 3: Create Your First Data Pipeline**

### **A. Choose a Category**

Start with one category. Let's say **medication-info**.

### **B. Create the Ingestion Script**

You'll need to create `pipelines/ingest_medication_info.py` (similar to the symptom-data example I created).

### **C. Define Your Data Schema**

Decide what fields you need:

```json
{
  "drug_name": "string",
  "generic_name": "string",
  "dosage_forms": ["tablet", "liquid"],
  "indications": ["text"],
  "contraindications": ["text"],
  "side_effects": ["text"],
  "drug_interactions": ["text"],
  "source": "string",
  "last_updated": "date"
}
```

## **Step 4: Implement the Ingestion Pipeline**

### **A. Data Source Integration**

```python
# Example: FDA API integration
import requests

def fetch_fda_drug_data():
    url = "https://api.fda.gov/drug/label.json"
    response = requests.get(url, params={"limit": 100})
    return response.json()
```

### **B. Data Processing**

```python
def process_drug_data(raw_data):
    processed = []
    for drug in raw_data['results']:
        processed.append({
            "drug_name": drug.get("openfda", {}).get("brand_name", [""])[0],
            "generic_name": drug.get("openfda", {}).get("generic_name", [""])[0],
            "indications": drug.get("indications_and_usage", [""]),
            # ... other fields
        })
    return processed
```

### **C. Save to Repository Structure**

```python
# Save to data/medication-info/raw/
# Create metadata.json with provenance info
```

## **Step 5: Run Your Pipeline**

```bash
# 1. Start infrastructure
make dev-up

# 2. Run your ingestion
make ingest cat=medication-info

# 3. Check the data
ls data/medication-info/raw/
cat data/medication-info/meta.json
```

## **Step 6: Process and Clean the Data**

### **A. Create Cleaning Pipeline**

Create `pipelines/chunk_clean_medication_info.py`:

- Remove duplicates
- Standardize text formatting
- Extract key information
- Handle missing data

### **B. Run Cleaning**

```bash
dvc repro chunk_clean_medication-info
```

## **Step 7: Generate Embeddings**

### **A. Create Embedding Pipeline**

Create `pipelines/embed_medication_info.py`:

- Convert text to vector embeddings
- Store in vector database (pgvector/Qdrant)
- Add metadata for retrieval

### **B. Run Embedding**

```bash
dvc repro embed_medication-info
```

## **Step 8: Create Training Datasets**

### **A. Create Split Pipeline**

Create `pipelines/split_medication_info.py`:

- Split data into train/validation/test
- Ensure no data leakage
- Create Arrow/Parquet files

### **B. Run Split**

```bash
dvc repro split_medication-info
```

## **Step 9: Test Your Data Pipeline**

```bash
# Run the full pipeline
dvc repro --targets split_medication-info

# Check results
ls datasets/medication-info/
ls vector_store/medication-info/
```

## **Step 10: Add More Categories**

Repeat the process for other categories:

- **symptom-data** (I already created a sample)
- **provider-directory**
- **epidemiology**

## **Step 11: Train Your First Model**

```bash
# Train on your data
python training/train.py experiment=bert-small

# Check results in MLflow
# Open http://localhost:5000
```

## **Step 12: Test the API**

```bash
# Start the API
make api

# Test a query
curl "http://localhost:8000/api/v1/query?q=What are the side effects of aspirin?"
```

## **Key Tips:**

1. **Start Small**: Begin with one category and a small dataset
2. **Validate Data**: Always check data quality and completeness
3. **Document Sources**: Keep track of where data comes from
4. **Version Control**: Use DVC to track data versions
5. **Test Incrementally**: Test each pipeline stage before moving to the next

## **Common Data Sources to Start With:**

- **FDA Drug Database**: https://open.fda.gov/apis/
- **ICD-10 Codes**: WHO classification system
- **PubMed**: Medical literature abstracts
- **CMS Provider Data**: Medicare provider information
- **CDC Data**: Public health statistics

## **Data Quality Checklist:**

- [ ] Data is properly formatted and structured
- [ ] No duplicate records
- [ ] Missing values are handled appropriately
- [ ] Text is cleaned and normalized
- [ ] Metadata includes source and timestamp
- [ ] Data is validated against schema
- [ ] PHI/PII is properly handled
- [ ] Data versioning is tracked

## **Troubleshooting Common Issues:**

### **DVC Issues:**

```bash
# If DVC cache is corrupted
dvc gc --force

# If remote is not configured
dvc remote add -d myremote s3://your-bucket
```

### **Docker Issues:**

```bash
# If services won't start
docker-compose down
docker system prune -f
docker-compose up -d
```

### **Data Pipeline Issues:**

```bash
# Check DVC pipeline status
dvc status

# Reproduce specific stage
dvc repro --targets ingest_medication-info

# Check logs
dvc repro --targets ingest_medication-info --verbose
```

This gives you a complete workflow from raw data to trained models!

# Medical Data Classifications

This document provides a comprehensive list of all medical data classifications supported by the Novitas data management system.

## Classification Structure

The classification system uses a three-level structure:

1. **Primary Type** - High-level data structure
2. **Secondary Type** - Specific data category
3. **Content Category** - Granular subcategory (optional)

### Default/Fallback Values

- **Primary Type**: Defaults to `unstructured_text` if not specified
- **Secondary Type**: Defaults to `unknown` if not detected
- **Content Category**: Defaults to `general` if not detected

---

## 1. Primary Types

The top-level classification based on data structure:

### 1.1 Structured Data
- **Description**: Data with defined schema, typically tabular or key-value pairs
- **Formats**: CSV, JSON (structured), Parquet, Excel, XML (structured), Database tables
- **Examples**: Medical codes, lab results, medication databases

### 1.2 Unstructured Text
- **Description**: Free-form text without rigid structure
- **Formats**: PDF, TXT, DOCX, conversations, narratives
- **Examples**: Clinical notes, research papers, patient conversations

### 1.3 Semi-Structured Data
- **Description**: Data with some structure but flexible schema
- **Formats**: JSON (flexible), XML (flexible), EHR formats, forms
- **Examples**: Electronic Health Records, medical forms, structured reports

---

## 2. Secondary Types

Specific categories of medical data:

### 2.1 Medical Dictionaries
- **Description**: Reference data, medical terminology, coding systems
- **Examples**:
  - ICD-10/ICD-11 Codes
  - SNOMED CT
  - RxNorm (Medications)
  - Medical Terminology
  - CPT Codes
  - HCPCS Codes
  - LOINC Codes
  - NDC Codes

### 2.2 Clinical Data
- **Description**: Patient clinical information, measurements, and documentation
- **Examples**:
  - Lab Results
  - Vital Signs
  - Diagnostic Codes
  - Imaging Reports
  - Pathology Reports
  - Test Results
  - Clinical Notes
  - Discharge Summaries
  - Progress Notes
  - Operative Reports

### 2.3 Reference Data
- **Description**: Clinical guidelines, protocols, reference information, educational content, and research literature
- **Examples**:
  - Drug Interactions
  - Treatment Protocols
  - Clinical Guidelines
  - Best Practices
  - Care Pathways
  - Decision Support Rules
  - Medical Textbooks
  - Training Materials
  - Continuing Education
  - Educational Guides
  - Research Papers (PDF)
  - Clinical Trials
  - Case Studies
  - Meta-Analyses
  - Systematic Reviews
  - Journal Articles
  - Conference Proceedings

### 2.4 Medical Conversations
- **Description**: Dialogue and communication records
- **Examples**:
  - Patient-Provider Dialogues
  - Telemedicine Transcripts
  - Clinical Consultations
  - Patient Interviews
  - Provider-Provider Consultations
  - Call Center Transcripts

### 2.5 Epidemiology Data
- **Description**: Population health and epidemiological data
- **Examples**:
  - Disease Surveillance
  - Public Health Reports
  - Population Statistics
  - Outbreak Data
  - Health Trends
  - Incidence/Prevalence Data

---

## 3. Content Categories

More specific classifications within secondary types (optional granular subcategories):

### Medical Dictionaries
- `codes` - All medical codes (ICD, medication, procedure, diagnosis codes)
- `terminology` - Medical terminology and vocabularies (SNOMED, medical terminology)

### Clinical Data
- `test_results` - Lab results, test results, vital signs
- `reports` - Imaging reports, pathology reports
- `clinical_notes` - Clinical notes, discharge summaries, progress notes, operative reports

### Reference Data
- `guidelines_protocols` - Treatment protocols, clinical guidelines, care pathways, decision support
- `drug_information` - Drug interactions and medication information
- `educational_materials` - Medical textbooks, training materials, educational content
- `research_publications` - Research papers, journal articles, case studies, meta-analyses, systematic reviews
- `clinical_trials` - Clinical trial data and protocols

### Medical Conversations
- `patient_interactions` - Patient-provider dialogues, telemedicine transcripts, clinical consultations, patient interviews
- `provider_interactions` - Provider consultations, call center transcripts

### Epidemiology Data
- `surveillance` - Disease surveillance, outbreak data
- `public_health_reports` - Public health reports
- `statistics` - Population statistics, health trends

---

## Complete Classification Example

```yaml
classification:
  primary_type: "unstructured_text"
  secondary_type: "medical_conversations"
  content_category: "patient_interactions"
  auto_classify: true
```

---

## Classification Detection

The system automatically detects classifications based on:

1. **Filename patterns**: Regex patterns matching file names
2. **File extensions**: File type indicators
3. **Content analysis**: Keyword matching in file content
4. **Configuration**: Explicit configuration in `dataset_configs.yaml`

### Detection Patterns

The AI extraction system uses these patterns (defined in `config/ai_prompts.py`):

- **Medical Conversations**: Keywords like "conversation", "dialogue", "transcript", "patient", "provider"
- **Reference Data**: Keywords like "guideline", "protocol", "textbook", "training", "education", "abstract", "methodology", "research", "paper", "study", "trial"
- **Medical Dictionaries**: Keywords like "icd", "snomed", "rxnorm", "terminology", "code"
- **Clinical Data**: Keywords like "clinical note", "discharge", "lab result", "vital sign", "diagnosis"
- **Epidemiology Data**: Keywords like "surveillance", "outbreak", "prevalence", "incidence", "epidemiology"

---

## Adding New Classifications

To add new classification types:

1. **Update `config/dataset_configs.yaml`**: Add classification metadata to dataset config
2. **Update `config/ai_prompts.py`**: Add patterns to the relevant prompt template if needed
3. **Update this document**: Add new types to the appropriate section

---

## Usage

Classifications are automatically applied during:
- Data ingestion (from config)
- Classification pipeline (automatic detection)
- Manual classification (via configuration)

View classifications:
```bash
cat data/<category>/metadata/classifications.json
cat data/<category>/meta.json | grep -A 10 classification
```

---

**Last Updated**: 2024-01-15  
**Version**: 2.0

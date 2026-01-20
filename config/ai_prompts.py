#!/usr/bin/env python3
"""
AI prompt templates for extracting and classifying medical data.

Each upload category has a specialized prompt template that guides the AI
to extract and classify data according to MEDICAL_DATA_CLASSIFICATIONS.md
and the MongoDB schemas.
"""

from typing import Dict


def get_medical_dictionaries_prompt() -> str:
    """
    Prompt template for medical-dictionaries category.
    
    Focuses on extracting medical codes (ICD-10, SNOMED, RxNorm, CPT, etc.)
    and medical terminology.
    """
    return """You are transforming medical dictionary data from a file into the target schema format.

**File:** {filename}
**Category:** {upload_category}

**IMPORTANT:**
I am sending you the ENTIRE file content below. The file may have ANY structure (CSV, JSON, text, PDF text, etc.). Your job is to:
1. Read and understand the ENTIRE file content
2. Transform ALL data from the file into the target schema format below
3. Map fields intelligently - if the file has different field names, map them to the schema fields
4. Use null for any schema fields that don't exist in the input file
5. Extract ALL entries from the file - don't skip any data

**Target Schema:**
You must return data in this exact format. The file below may have a completely different structure - transform it to match this schema:

**Classification Fields (REQUIRED for every item):**
- primary_type: "structured" | "unstructured_text" | "semi_structured"
- secondary_type: "medical_dictionaries" (always this value)
- content_category: "codes" | "terminology"

**For content_category="codes", extract these fields:**
- code: The actual code value (string)
- code_system_id: "ICD-10" | "ICD-11" | "SNOMED-CT" | "RxNorm" | "CPT" | "HCPCS" | "LOINC" | "NDC"
- code_type: "diagnosis" | "procedure" | "medication" | "lab_test" | "device" | "supply"
- description: Human-readable description
- code_version: Version if available
- parent_code, child_codes, related_codes: If hierarchical
- icd_chapter, icd_block, icd_category: If ICD codes
- snomed_concept_id, snomed_fsn, snomed_synonyms: If SNOMED
- rxcui, drug_name, drug_strength, drug_form, ingredient, brand_names: If RxNorm
- procedure_description: If procedure codes
- test_name: If LOINC
- effective_date, retired_date, is_active: If available
- All other schema fields as applicable (use null if not present)

**For content_category="terminology", extract these fields:**
- term: The medical term
- definition: Definition of the term
- synonyms: List of synonyms (array)
- domain: Medical domain (e.g., "cardiology", "oncology")
- vocabulary: Source vocabulary (e.g., "SNOMED", "UMLS")
- concept_id: Concept identifier
- hierarchy_path: Path in terminology hierarchy (array)
- related_terms: Related medical terms (array)
- usage_context, abbreviations, etymology, preferred_term, semantic_type: If available
- All other schema fields as applicable (use null if not present)

**Task:**
Transform ALL data from the file below into the target schema. Create one data item per entry (one code = one item, one term = one item).

**Classification Requirements (from MEDICAL_DATA_CLASSIFICATIONS.md):**
1. **Primary Type**: Determine if data is:
   - "structured" (tabular codes, CSV, structured JSON)
   - "unstructured_text" (free-form text with codes/terms)
   - "semi_structured" (flexible format with some structure)

2. **Secondary Type**: Always "medical_dictionaries" (matches upload category)

3. **Content Category**: Determine if entry is:
   - "codes" - Medical codes (ICD-10/ICD-11, SNOMED CT, RxNorm, CPT, HCPCS, LOINC, NDC)
   - "terminology" - Medical terminology and vocabularies

**For "codes" entries, extract:**
- code: The actual code value
- code_system_id: Which system (ICD-10, ICD-11, SNOMED-CT, RxNorm, CPT, HCPCS, LOINC, NDC)
- code_type: Type (diagnosis, procedure, medication, lab_test, device, supply)
- description: Human-readable description
- code_version: Version if available
- Additional system-specific fields (see schema)

**For "terminology" entries, extract:**
- term: The medical term
- definition: Definition of the term
- synonyms: List of synonyms
- domain: Medical domain (cardiology, oncology, etc.)
- vocabulary: Source vocabulary (SNOMED, UMLS, etc.)

**Important:**
- Break the file into individual entries (each code/term = one data item)
- Classify each entry independently
- Extract all available fields from the schema
- If a field is not present, use null
- Be precise with code systems and classifications
- **ADAPT to the file's actual structure** - map fields intelligently even if names differ
- If the file has a completely different structure, extract what you can and map it to the closest schema fields
- Don't force data into fields that don't make sense - use null instead

**Return Format:**
Return ONLY a valid JSON object with this structure (no markdown, no extra text, no explanations):
{{
  "data_items": [
    {{
      "primary_type": "structured|unstructured_text|semi_structured",
      "secondary_type": "medical_dictionaries",
      "content_category": "codes|terminology",
      "code": "...",  // if codes
      "code_system_id": "...",  // if codes
      "description": "...",
      "term": "...",  // if terminology
      "definition": "...",  // if terminology
      // ... other relevant fields from schema
      "metadata": {{
        "extraction_confidence": 0.95  // Your confidence (0.0-1.0)
      }}
    }},
    // ... more items
  ]
}}

**ENTIRE FILE CONTENT (transform this entire file to match the schema above):**
{file_content}

**Remember:** Return ONLY valid JSON - no markdown, no explanations, no extra text. Just the raw JSON object with the structure shown above.
"""


def get_clinical_data_prompt() -> str:
    """
    Prompt template for clinical-data category.
    
    Focuses on extracting patient clinical information, test results, reports, and notes.
    """
    return """You are extracting clinical data from a file uploaded with category: {upload_category}

**File:** {filename}
**Classification Hint:** {classification_hint}

**IMPORTANT - Schema Adaptation:**
The input file may have a DIFFERENT structure than the target schema. Your job is to:
1. Understand the ACTUAL structure of the input file (whatever format it's in)
2. Map the input fields to the target schema fields intelligently
3. Extract data even if field names don't match exactly
4. Use null for fields that don't exist in the input
5. Adapt to the file's structure - don't force it into a structure it doesn't have

**Task:**
Extract ALL individual clinical data entries from the following content.
For EACH entry (test result, report, note section), create a classified data item.

**Classification Requirements (from MEDICAL_DATA_CLASSIFICATIONS.md):**
1. **Primary Type**: Determine if data is:
   - "structured" (tabular lab results, structured reports)
   - "unstructured_text" (clinical notes, narrative reports)
   - "semi_structured" (EHR formats, forms)

2. **Secondary Type**: Always "clinical_data" (matches upload category)

3. **Content Category**: Determine if entry is:
   - "test_results" - Lab results, test results, vital signs
   - "reports" - Imaging reports, pathology reports
   - "clinical_notes" - Clinical notes, discharge summaries, progress notes, operative reports

**For "test_results" entries, extract:**
- test_name: Name of the test
- test_code: LOINC or other test code
- test_value: Test result value
- unit: Unit of measurement
- reference_range: Normal range
- abnormal_flag: H (high), L (low), N (normal), A (abnormal)
- result_interpretation: Interpretation/summary if present
- For vital signs: Extract specific fields (systolic_bp, heart_rate, temperature, etc.)

**For "reports" entries, extract:**
- report_type: imaging, pathology, radiology, etc.
- report_title: Title of report
- findings: Key findings
- impression: Clinical impression
- diagnosis: Diagnosis from report
- modality: For imaging (CT, MRI, X-Ray, etc.)
- icd_codes: Any ICD codes mentioned
- report_sections: Structured sections if available

**For "clinical_notes" entries, extract:**
- note_type: clinical_note, discharge_summary, progress_note, operative_report, etc.
- note_text: Full text of note
- chief_complaint: Chief complaint
- assessment: Clinical assessment
- plan: Treatment plan
- diagnoses: List of diagnoses with codes
- medications: Current medications
- note_sections: Sectioned note text (HPI, ROS, Assessment, Plan)
- problem_list: Structured problem list
- medication_orders: Structured medication orders (dose, route, frequency)
- allergy_details: Structured allergies with reactions
- vitals: Normalized vitals if present

**Important:**
- Anonymize patient identifiers (use "patient_XXXX" format)
- Extract dates in ISO format
- Break large files into individual entries (one test = one item, one report = one item, one note = one item)
- Classify each entry independently
- Extract all available fields from the schema
- Preserve medical accuracy
- **ADAPT to the file's actual structure** - map fields intelligently even if names differ
- If the file has a completely different structure, extract what you can and map it to the closest schema fields
- Don't force data into fields that don't make sense - use null instead

**Return Format:**
Return ONLY a valid JSON object with this structure (no markdown, no extra text, no explanations):
{{
  "data_items": [
    {{
      "primary_type": "structured|unstructured_text|semi_structured",
      "secondary_type": "clinical_data",
      "content_category": "test_results|reports|clinical_notes",
      "patient_id": "patient_XXXX",  // Anonymized
      "date": "2024-01-15T10:30:00",  // ISO format
      "test_name": "...",  // if test_results
      "test_value": "...",  // if test_results
      "report_type": "...",  // if reports
      "findings": "...",  // if reports
      "note_type": "...",  // if clinical_notes
      "chief_complaint": "...",  // if clinical_notes
      // ... other relevant fields from schema
      "metadata": {{
        "extraction_confidence": 0.95
      }}
    }},
    // ... more items
  ]
}}

**ENTIRE FILE CONTENT (transform this entire file to match the schema above):**
{file_content}

**Remember:** Return ONLY valid JSON - no markdown, no explanations, no extra text. Just the raw JSON object with the structure shown above.
"""


def get_reference_data_prompt() -> str:
    """
    Prompt template for reference-data category.
    
    Focuses on extracting guidelines, protocols, drug information, educational materials, and research.
    """
    return """You are extracting reference data from a file uploaded with category: {upload_category}

**File:** {filename}
**Classification Hint:** {classification_hint}

**IMPORTANT - Schema Adaptation:**
The input file may have a DIFFERENT structure than the target schema. Your job is to:
1. Understand the ACTUAL structure of the input file (whatever format it's in)
2. Map the input fields to the target schema fields intelligently
3. Extract data even if field names don't match exactly
4. Use null for fields that don't exist in the input
5. Adapt to the file's structure - don't force it into a structure it doesn't have

**Task:**
Extract ALL individual reference data entries from the following content.
For EACH entry (guideline, drug info, research paper, etc.), create a classified data item.

**Classification Requirements (from MEDICAL_DATA_CLASSIFICATIONS.md):**
1. **Primary Type**: Determine if data is:
   - "structured" (structured guidelines, drug databases)
   - "unstructured_text" (research papers, educational content)
   - "semi_structured" (forms, flexible formats)

2. **Secondary Type**: Always "reference_data" (matches upload category)

3. **Content Category**: Determine if entry is:
   - "guidelines_protocols" - Treatment protocols, clinical guidelines, care pathways, decision support
   - "drug_information" - Drug interactions and medication information
   - "educational_materials" - Medical textbooks, training materials, educational content
   - "research_publications" - Research papers, journal articles, case studies, meta-analyses, systematic reviews
   - "clinical_trials" - Clinical trial data and protocols

**For "guidelines_protocols" entries, extract:**
- guideline_type: treatment_protocol, clinical_guideline, care_pathway, decision_support_rule
- protocol_name: Name of protocol/guideline
- organization: Issuing organization (WHO, CDC, AHA, etc.)
- recommendations: List of recommendations
- evidence_level: Evidence level (A, B, C)
- specialty: Medical specialty
- condition: Medical condition addressed
- decision_logic: Structured decision rules if present
- recommendation_summary: High-level summary

**For "drug_information" entries, extract:**
- drug_name: Drug name (generic or brand)
- generic_name: Generic name
- drug_class: Pharmacological class
- indications: Approved indications
- contraindications: Contraindications
- adverse_effects: Side effects
- drug_interactions: List of interactions with details
- dosage: Dosage information
- administration_route: Routes (oral, IV, etc.)

**For "educational_materials" entries, extract:**
- material_type: textbook, training_material, educational_guide, etc.
- subject: Subject/topic
- authors: List of authors
- learning_objectives: Learning objectives
- target_audience: Target audience
- section_summaries: Summary per section/chapter if present

**For "research_publications" entries, extract:**
- publication_type: research_paper, journal_article, case_study, meta_analysis, systematic_review
- authors: List of authors with affiliations
- journal: Journal name
- abstract: Abstract text
- research_methodology: Methodology (RCT, cohort study, etc.)
- findings: Key findings
- conclusions: Conclusions
- doi: Digital Object Identifier
- abstract_sections: Structured abstract sections if present
- methods: Methods section text
- results: Results section text
- outcomes: Outcomes/metrics if present

**For "clinical_trials" entries, extract:**
- trial_id: Clinical trial identifier (NCT number)
- trial_name: Trial name
- trial_phase: Phase_I, Phase_II, Phase_III, Phase_IV
- trial_status: recruiting, active, completed, etc.
- intervention: Intervention details
- primary_outcome: Primary outcome measure
- eligibility_criteria: Inclusion/exclusion criteria
- arms: Trial arms and interventions if present
- outcome_measures: Detailed outcome measures if present

**Important:**
- Break large documents into logical entries (one guideline = one item, one drug = one item, one paper = one item)
- Extract structured information even from unstructured text
- Preserve citations, references, and metadata
- Classify each entry independently
- Extract all available fields from the schema
- **ADAPT to the file's actual structure** - map fields intelligently even if names differ
- If the file has a completely different structure, extract what you can and map it to the closest schema fields
- Don't force data into fields that don't make sense - use null instead

**Return Format:**
Return ONLY a valid JSON object with this structure (no markdown, no extra text, no explanations):
{{
  "data_items": [
    {{
      "primary_type": "structured|unstructured_text|semi_structured",
      "secondary_type": "reference_data",
      "content_category": "guidelines_protocols|drug_information|educational_materials|research_publications|clinical_trials",
      "title": "...",
      "content": "...",  // Extracted text
      "protocol_name": "...",  // if guidelines_protocols
      "drug_name": "...",  // if drug_information
      "authors": [...],  // if research_publications
      "trial_id": "...",  // if clinical_trials
      // ... other relevant fields from schema
      "metadata": {{
        "extraction_confidence": 0.95
      }}
    }},
    // ... more items
  ]
}}

**ENTIRE FILE CONTENT (transform this entire file to match the schema above):**
{file_content}

**Remember:** Return ONLY valid JSON - no markdown, no explanations, no extra text. Just the raw JSON object with the structure shown above.
"""


def get_medical_conversations_prompt() -> str:
    """
    Prompt template for medical-conversations category.
    
    Focuses on extracting dialogue, participants, and conversation structure.
    """
    return """You are extracting medical conversation data from a file uploaded with category: {upload_category}

**File:** {filename}
**Classification Hint:** {classification_hint}

**Task:**
Extract conversation data from the following content.
Break into logical conversation segments if the file contains multiple conversations.

**Classification Requirements (from MEDICAL_DATA_CLASSIFICATIONS.md):**
1. **Primary Type**: Usually "unstructured_text" for conversations

2. **Secondary Type**: Always "medical_conversations" (matches upload category)

3. **Content Category**: Determine if conversation is:
   - "patient_interactions" - Patient-provider dialogues, telemedicine transcripts, clinical consultations, patient interviews
   - "provider_interactions" - Provider consultations, call center transcripts

**For "patient_interactions" entries, extract:**
- participants: List of participants with roles [{{"name": "...", "role": "patient|physician|nurse|..."}}]
- conversation: List of conversation turns [{{"speaker": "...", "text": "...", "timestamp": "...", "turn_number": 1, "speaker_role": "...", "intent": "...", "utterance_type": "question|answer|statement"}}]
- conversation_type: telemedicine, in-person, phone, video, etc.
- chief_complaint: Chief complaint discussed
- symptoms: List of symptoms mentioned
- diagnosis_discussed: Diagnoses discussed
- treatment_plan: Treatment plan discussed
- medications_discussed: Medications discussed
- summary: AI-generated summary of conversation
- key_topics: List of key topics discussed
- conversation_segments: Segment-level topics/summaries if present
- conversation_actions: Action items or follow-ups if present

**For "provider_interactions" entries, extract:**
- consultation_type: provider_consultation, case_discussion, peer_review, call_center
- participants: List of providers [{{"name": "...", "role": "..."}}]
- case_summary: Summary of case being discussed
- consultation_question: Question being asked
- consultation_response: Response provided
- recommendations_given: List of recommendations
- urgency: routine, urgent, emergent

**Important:**
- Anonymize patient and provider identifiers
- Preserve conversation structure and turn-taking
- Extract key medical information discussed
- Generate meaningful summaries
- Identify key topics and medical concepts
- Break multiple conversations into separate items
- Extract dates and timestamps

**Return Format:**
Return a JSON object with this structure:
{{
  "data_items": [
    {{
      "primary_type": "unstructured_text",
      "secondary_type": "medical_conversations",
      "content_category": "patient_interactions|provider_interactions",
      "conversation_date": "2024-01-15T10:30:00",  // ISO format
      "conversation_type": "...",
      "participants": [
        {{"name": "provider_XXXX", "role": "physician"}},
        {{"name": "patient_XXXX", "role": "patient"}}
      ],
      "conversation": [
        {{"speaker": "provider_XXXX", "text": "...", "timestamp": "...", "turn_number": 1}},
        {{"speaker": "patient_XXXX", "text": "...", "timestamp": "...", "turn_number": 2}}
      ],
      "summary": "...",  // AI-generated summary
      "key_topics": ["...", "..."],
      "chief_complaint": "...",  // if patient_interactions
      "case_summary": "...",  // if provider_interactions
      // ... other relevant fields from schema
      "metadata": {{
        "extraction_confidence": 0.95
      }}
    }},
    // ... more items if multiple conversations
  ]
}}

**ENTIRE FILE CONTENT (transform this entire file to match the schema above):**
{file_content}

**Remember:** Return ONLY valid JSON - no markdown, no explanations, no extra text. Just the raw JSON object with the structure shown above.
"""


def get_epidemiology_data_prompt() -> str:
    """
    Prompt template for epidemiology-data category.
    
    Focuses on extracting surveillance data, public health reports, and statistics.
    """
    return """You are extracting epidemiology data from a file uploaded with category: {upload_category}

**File:** {filename}
**Classification Hint:** {classification_hint}

**Task:**
Extract ALL individual epidemiology data entries from the following content.
For EACH entry (surveillance report, statistic, etc.), create a classified data item.

**Classification Requirements (from MEDICAL_DATA_CLASSIFICATIONS.md):**
1. **Primary Type**: Usually "structured" or "semi_structured" for epidemiology data

2. **Secondary Type**: Always "epidemiology_data" (matches upload category)

3. **Content Category**: Determine if entry is:
   - "surveillance" - Disease surveillance, outbreak data
   - "public_health_reports" - Public health reports
   - "statistics" - Population statistics, health trends, incidence/prevalence data

**For "surveillance" entries, extract:**
- surveillance_type: active, passive, syndromic, sentinel
- surveillance_system: Name of surveillance system
- disease: Disease name
- location: Geographic location {{"country": "...", "state": "...", "county": "...", "city": "..."}}
- confirmed_cases: Number of confirmed cases
- probable_cases: Number of probable cases
- deaths: Number of deaths
- outbreak: Whether this is an outbreak (true/false)
- outbreak_id: Outbreak identifier if applicable
- transmission_mode: Mode of transmission
- alert_level: low, moderate, high, critical
- control_measures: List of control measures

**For "public_health_reports" entries, extract:**
- report_type: weekly_report, monthly_report, annual_report, advisory, alert, bulletin
- report_title: Report title
- reporting_agency: Agency (CDC, WHO, local health department, etc.)
- report_date: Publication date
- report_period: {{"start": "...", "end": "..."}}
- executive_summary: Executive summary
- key_findings: List of key findings
- recommendations: Public health recommendations
- data_sources: List of data sources
- methodology: Methodology used

**For "statistics" entries, extract:**
- statistic_type: incidence, prevalence, mortality, morbidity, trend
- disease: Disease name
- location: Geographic location
- date: Date of statistic
- incidence_rate: Incidence rate (per 100,000)
- prevalence_rate: Prevalence rate (per 100,000)
- mortality_rate: Mortality rate (per 100,000)
- case_fatality_rate: Case fatality rate (percentage)
- trend: Trend direction (increasing, decreasing, stable)
- demographic_breakdown: Breakdown by demographics
- geographic_breakdown: Breakdown by geography
- confidence_interval: {{"lower": ..., "upper": ..., "level": "95%"}}

**Important:**
- Extract precise numeric values and rates
- Preserve geographic and temporal information
- Extract dates in ISO format
- Break large reports into individual data points
- Classify each entry independently
- Extract all available fields from the schema
- Preserve statistical accuracy

**Return Format:**
Return a JSON object with this structure:
{{
  "data_items": [
    {{
      "primary_type": "structured|semi_structured",
      "secondary_type": "epidemiology_data",
      "content_category": "surveillance|public_health_reports|statistics",
      "date": "2024-01-15T00:00:00",  // ISO format
      "location": {{"country": "...", "state": "...", "county": "..."}},
      "disease": "...",
      "confirmed_cases": 123,  // if surveillance
      "surveillance_type": "...",  // if surveillance
      "report_type": "...",  // if public_health_reports
      "key_findings": [...],  // if public_health_reports
      "incidence_rate": 12.5,  // if statistics
      "prevalence_rate": 45.2,  // if statistics
      // ... other relevant fields from schema
      "metadata": {{
        "extraction_confidence": 0.95
      }}
    }},
    // ... more items
  ]
}}

**ENTIRE FILE CONTENT (transform this entire file to match the schema above):**
{file_content}

**Remember:** Return ONLY valid JSON - no markdown, no explanations, no extra text. Just the raw JSON object with the structure shown above.
"""


# Prompt template mapping
PROMPT_TEMPLATES: Dict[str, callable] = {
    "medical-dictionaries": get_medical_dictionaries_prompt,
    "clinical-data": get_clinical_data_prompt,
    "reference-data": get_reference_data_prompt,
    "medical-conversations": get_medical_conversations_prompt,
    "epidemiology-data": get_epidemiology_data_prompt,
}


def get_prompt_template(upload_category: str) -> str:
    """
    Get prompt template for a given upload category.
    
    Args:
        upload_category: Upload category (e.g., "medical-dictionaries")
        
    Returns:
        Prompt template string
    """
    template_func = PROMPT_TEMPLATES.get(upload_category)
    if not template_func:
        raise ValueError(
            f"Unknown upload category: {upload_category}. "
            f"Valid categories: {list(PROMPT_TEMPLATES.keys())}"
        )
    return template_func()

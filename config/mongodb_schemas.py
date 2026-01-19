#!/usr/bin/env python3
"""
MongoDB schema definitions for processed data.

Each collection represents one upload category, and each document represents
one extracted data item from a file. Documents include classification fields
based on MEDICAL_DATA_CLASSIFICATIONS.md.

This file provides detailed schemas with specific fields for each content category
as defined in MEDICAL_DATA_CLASSIFICATIONS.md.
"""

from typing import Any, Dict, List, Optional
from datetime import datetime


# Common fields that all documents must have
COMMON_FIELDS = {
    "source_file": str,  # S3 key of original file
    "upload_category": str,  # Upload category (e.g., "medical-dictionaries")
    "primary_type": str,  # "structured", "unstructured_text", "semi_structured"
    "secondary_type": str,  # Matches collection name (e.g., "medical_dictionaries")
    "content_category": str,  # Granular subcategory from MEDICAL_DATA_CLASSIFICATIONS.md
    "search_text": Optional[str],  # Normalized text for full-field search
    "metadata": {
        "uploaded_at": str,  # ISO format datetime
        "processed_at": str,  # ISO format datetime
        "original_filename": str,
        "extraction_confidence": float,  # AI confidence score (0.0-1.0)
        "ai_model": Optional[str],  # AI model used for extraction (e.g., "gpt-4")
        "processing_duration_seconds": Optional[float],  # Time taken to process
    },
}


def get_medical_dictionaries_schema() -> Dict[str, Any]:
    """
    Schema for medical_dictionaries collection.
    
    Used when upload_category = "medical-dictionaries"
    
    Content categories:
    - "codes": ICD-10/ICD-11, SNOMED CT, RxNorm, CPT, HCPCS, LOINC, NDC codes
    - "terminology": Medical terminology and vocabularies (SNOMED, medical terminology)
    
    Based on MEDICAL_DATA_CLASSIFICATIONS.md section 2.1
    """
    return {
        **COMMON_FIELDS,
        
        # ===== Fields for content_category="codes" =====
        "code": Optional[str],  # The actual code value (e.g., "E11.9", "123456789")
        "code_system": Optional[str],  # Coding system name
        # Specific code system identifiers:
        "code_system_id": Optional[str],  # Standard identifier: "ICD-10", "ICD-11", "SNOMED-CT", "RxNorm", "CPT", "HCPCS", "LOINC", "NDC"
        "code_type": Optional[str],  # Type of code: "diagnosis", "procedure", "medication", "lab_test", "device", "supply"
        "description": Optional[str],  # Human-readable description of the code
        "long_description": Optional[str],  # Extended description if available
        "parent_code": Optional[str],  # Parent code in hierarchy (for ICD, SNOMED)
        "child_codes": Optional[List[str]],  # Child codes in hierarchy
        "code_version": Optional[str],  # Version of the coding system (e.g., "ICD-10-CM 2024")
        "effective_date": Optional[str],  # Date when code became effective
        "retired_date": Optional[str],  # Date when code was retired (if applicable)
        "is_active": Optional[bool],  # Whether code is currently active
        "related_codes": Optional[List[str]],  # Related codes (e.g., mapping/crosswalk)
        "code_hierarchy": Optional[List[str]],  # Normalized hierarchy path
        
        # ICD-specific fields
        "icd_chapter": Optional[str],  # ICD chapter (e.g., "Diseases of the circulatory system")
        "icd_block": Optional[str],  # ICD block within chapter
        "icd_category": Optional[str],  # ICD category
        
        # SNOMED-specific fields
        "snomed_concept_id": Optional[str],  # SNOMED concept ID
        "snomed_fsn": Optional[str],  # Fully Specified Name
        "snomed_synonyms": Optional[List[str]],  # List of synonyms
        "snomed_hierarchy": Optional[List[str]],  # Hierarchy path
        
        # RxNorm-specific fields (medications)
        "rxcui": Optional[str],  # RxNorm Concept Unique Identifier
        "drug_name": Optional[str],  # Drug name
        "drug_strength": Optional[str],  # Drug strength (e.g., "10mg")
        "drug_form": Optional[str],  # Drug form (e.g., "tablet", "capsule", "injection")
        "ingredient": Optional[str],  # Active ingredient
        "brand_names": Optional[List[str]],  # Brand names
        "generic_name": Optional[str],  # Generic name
        
        # CPT/HCPCS-specific fields (procedures)
        "procedure_description": Optional[str],  # Procedure description
        "cpt_category": Optional[str],  # CPT category (I, II, III)
        "modifier_codes": Optional[List[str]],  # CPT/HCPCS modifiers
        "billing_code": Optional[str],  # Billing code
        
        # LOINC-specific fields (lab tests)
        "loinc_component": Optional[str],  # Component being measured
        "loinc_property": Optional[str],  # Property type (e.g., "MCnc" for mass concentration)
        "loinc_time": Optional[str],  # Time aspect
        "loinc_system": Optional[str],  # System/specimen type
        "loinc_scale": Optional[str],  # Scale type (e.g., "Qn" for quantitative)
        "loinc_method": Optional[str],  # Method type
        "test_name": Optional[str],  # Common test name
        
        # NDC-specific fields (drugs/devices)
        "ndc_labeler": Optional[str],  # Labeler code
        "ndc_product": Optional[str],  # Product code
        "ndc_package": Optional[str],  # Package code
        "package_description": Optional[str],  # Package description
        
        # ===== Fields for content_category="terminology" =====
        "term": Optional[str],  # Medical term
        "definition": Optional[str],  # Definition of the term
        "synonyms": Optional[List[str]],  # List of synonyms
        "related_terms": Optional[List[str]],  # Related medical terms
        "domain": Optional[str],  # Medical domain (e.g., "cardiology", "oncology")
        "vocabulary": Optional[str],  # Source vocabulary (e.g., "SNOMED", "UMLS")
        "concept_id": Optional[str],  # Concept identifier in vocabulary
        "hierarchy_path": Optional[List[str]],  # Path in terminology hierarchy
        "usage_context": Optional[str],  # Context where term is used
        "abbreviations": Optional[List[str]],  # Common abbreviations
        "etymology": Optional[str],  # Etymology/word origin
        "preferred_term": Optional[str],  # Normalized preferred term
        "semantic_type": Optional[str],  # Semantic type label (e.g., "disease", "procedure")
    }


def get_clinical_data_schema() -> Dict[str, Any]:
    """
    Schema for clinical_data collection.
    
    Used when upload_category = "clinical-data"
    
    Content categories:
    - "test_results": Lab results, test results, vital signs
    - "reports": Imaging reports, pathology reports
    - "clinical_notes": Clinical notes, discharge summaries, progress notes, operative reports
    
    Based on MEDICAL_DATA_CLASSIFICATIONS.md section 2.2
    """
    return {
        **COMMON_FIELDS,
        
        # Common fields for all clinical data
        "patient_id": Optional[str],  # Anonymized patient identifier
        "encounter_id": Optional[str],  # Encounter/visit identifier
        "date": Optional[str],  # ISO format datetime of the clinical event
        "provider_id": Optional[str],  # Anonymized provider identifier
        "facility": Optional[str],  # Healthcare facility name (anonymized)
        "department": Optional[str],  # Department/specialty
        "record_source": Optional[str],  # Source system (EHR, lab, dictation, etc.)
        "encounter_type": Optional[str],  # inpatient, outpatient, emergency, telemedicine
        
        # ===== Fields for content_category="test_results" =====
        "test_name": Optional[str],  # Name of the test (e.g., "Complete Blood Count")
        "test_code": Optional[str],  # LOINC or other test code
        "test_category": Optional[str],  # "lab", "vital_sign", "diagnostic", "screening"
        "test_value": Optional[Any],  # Test result value (can be number, string, boolean)
        "numeric_value": Optional[float],  # Numeric value if applicable
        "text_value": Optional[str],  # Text value if applicable
        "unit": Optional[str],  # Unit of measurement (e.g., "mg/dL", "mmHg", "bpm")
        "reference_range": Optional[Dict[str, Any]],  # {"min": value, "max": value, "normal_range": "..."}
        "abnormal_flag": Optional[str],  # "H" (high), "L" (low), "N" (normal), "A" (abnormal)
        "critical_flag": Optional[bool],  # Whether result is critical
        "test_method": Optional[str],  # Method used for testing
        "specimen_type": Optional[str],  # Type of specimen (e.g., "blood", "urine", "tissue")
        "specimen_collection_date": Optional[str],  # When specimen was collected
        "result_status": Optional[str],  # "final", "preliminary", "corrected", "cancelled"
        "result_interpretation": Optional[str],  # Interpretation/summary of result
        "result_flags": Optional[List[str]],  # Additional flags (e.g., "hemolyzed")
        "result_detail": Optional[Dict[str, Any]],  # Normalized result detail payload
        
        # Vital signs specific
        "vital_sign_type": Optional[str],  # "blood_pressure", "heart_rate", "temperature", "respiratory_rate", "oxygen_saturation", "weight", "height", "bmi"
        "systolic_bp": Optional[float],  # Systolic blood pressure
        "diastolic_bp": Optional[float],  # Diastolic blood pressure
        "heart_rate": Optional[int],  # Heart rate (bpm)
        "temperature": Optional[float],  # Temperature (Celsius or Fahrenheit)
        "temperature_unit": Optional[str],  # "C" or "F"
        "respiratory_rate": Optional[int],  # Respiratory rate (per minute)
        "oxygen_saturation": Optional[float],  # SpO2 percentage
        "weight": Optional[float],  # Weight (kg or lbs)
        "weight_unit": Optional[str],  # "kg" or "lbs"
        "height": Optional[float],  # Height (cm or inches)
        "height_unit": Optional[str],  # "cm" or "in"
        "bmi": Optional[float],  # Body Mass Index
        
        # ===== Fields for content_category="reports" =====
        "report_type": Optional[str],  # "imaging", "pathology", "radiology", "laboratory", "diagnostic"
        "report_title": Optional[str],  # Title of the report
        "report_text": Optional[str],  # Full text of the report
        "findings": Optional[str],  # Key findings from the report
        "impression": Optional[str],  # Clinical impression/conclusion
        "recommendations": Optional[str],  # Recommendations from the report
        "technique": Optional[str],  # Technique used (for imaging)
        "contrast_used": Optional[bool],  # Whether contrast was used
        "body_part": Optional[str],  # Body part examined
        "modality": Optional[str],  # Imaging modality (e.g., "CT", "MRI", "X-Ray", "Ultrasound")
        "pathology_type": Optional[str],  # Type of pathology (e.g., "biopsy", "surgical", "cytology")
        "specimen_site": Optional[str],  # Site of specimen (for pathology)
        "diagnosis": Optional[str],  # Diagnosis from report
        "icd_codes": Optional[List[str]],  # ICD codes mentioned in report
        "cpt_codes": Optional[List[str]],  # CPT procedure codes
        "radiologist": Optional[str],  # Anonymized radiologist identifier
        "pathologist": Optional[str],  # Anonymized pathologist identifier
        "report_sections": Optional[Dict[str, Any]],  # Structured sections (e.g., {"findings": "...", "impression": "..."})
        
        # ===== Fields for content_category="clinical_notes" =====
        "note_type": Optional[str],  # "clinical_note", "discharge_summary", "progress_note", "operative_report", "consultation", "history_physical"
        "note_text": Optional[str],  # Full text of the clinical note
        "chief_complaint": Optional[str],  # Chief complaint
        "history_of_present_illness": Optional[str],  # HPI
        "review_of_systems": Optional[Dict[str, str]],  # ROS by system
        "physical_examination": Optional[str],  # Physical exam findings
        "assessment": Optional[str],  # Clinical assessment
        "plan": Optional[str],  # Treatment plan
        "diagnoses": Optional[List[Dict[str, str]]],  # List of diagnoses [{"code": "...", "description": "..."}]
        "procedures": Optional[List[Dict[str, str]]],  # List of procedures [{"code": "...", "description": "..."}]
        "medications": Optional[List[Dict[str, Any]]],  # Current medications
        "allergies": Optional[List[str]],  # Known allergies
        "discharge_disposition": Optional[str],  # Discharge disposition (for discharge summaries)
        "discharge_instructions": Optional[str],  # Discharge instructions
        "operative_procedure": Optional[str],  # Operative procedure (for operative reports)
        "surgeon": Optional[str],  # Anonymized surgeon identifier
        "anesthesia_type": Optional[str],  # Type of anesthesia
        "complications": Optional[str],  # Any complications
        "post_operative_diagnosis": Optional[str],  # Post-operative diagnosis
        "note_sections": Optional[Dict[str, str]],  # Normalized section text (e.g., {"assessment": "...", "plan": "..."})
        "problem_list": Optional[List[Dict[str, Any]]],  # Normalized problems list
        "medication_orders": Optional[List[Dict[str, Any]]],  # Structured meds with dose/route/frequency
        "allergy_details": Optional[List[Dict[str, Any]]],  # Structured allergies with reaction/severity
        "vitals": Optional[Dict[str, Any]],  # Normalized vitals (bp, hr, temp, etc.)
    }


def get_reference_data_schema() -> Dict[str, Any]:
    """
    Schema for reference_data collection.
    
    Used when upload_category = "reference-data"
    
    Content categories:
    - "guidelines_protocols": Treatment protocols, clinical guidelines, care pathways, decision support
    - "drug_information": Drug interactions and medication information
    - "educational_materials": Medical textbooks, training materials, educational content
    - "research_publications": Research papers, journal articles, case studies, meta-analyses, systematic reviews
    - "clinical_trials": Clinical trial data and protocols
    
    Based on MEDICAL_DATA_CLASSIFICATIONS.md section 2.3
    """
    return {
        **COMMON_FIELDS,
        
        # Common fields for all reference data
        "title": Optional[str],  # Title of the reference
        "content": Optional[str],  # Extracted text content
        "structured_data": Optional[Dict[str, Any]],  # AI-extracted structured fields
        "source": Optional[str],  # Source of the reference
        "url": Optional[str],  # URL if available
        "doi": Optional[str],  # Digital Object Identifier
        "keywords": Optional[List[str]],  # Keywords/tags
        
        # ===== Fields for content_category="guidelines_protocols" =====
        "guideline_type": Optional[str],  # "treatment_protocol", "clinical_guideline", "care_pathway", "decision_support_rule", "best_practice"
        "protocol_name": Optional[str],  # Name of the protocol/guideline
        "organization": Optional[str],  # Issuing organization (e.g., "WHO", "CDC", "AHA")
        "version": Optional[str],  # Version number
        "publication_date": Optional[str],  # Publication date
        "effective_date": Optional[str],  # Effective date
        "expiration_date": Optional[str],  # Expiration date
        "specialty": Optional[str],  # Medical specialty (e.g., "cardiology", "oncology")
        "condition": Optional[str],  # Medical condition addressed
        "target_population": Optional[str],  # Target patient population
        "recommendations": Optional[List[Dict[str, Any]]],  # List of recommendations
        "evidence_level": Optional[str],  # Evidence level (e.g., "A", "B", "C")
        "strength_of_recommendation": Optional[str],  # Strength (e.g., "strong", "moderate", "weak")
        "care_pathway_steps": Optional[List[Dict[str, Any]]],  # Steps in care pathway
        "decision_criteria": Optional[Dict[str, Any]],  # Decision support criteria
        "contraindications": Optional[List[str]],  # Contraindications
        "warnings": Optional[List[str]],  # Warnings
        "decision_logic": Optional[Dict[str, Any]],  # Normalized decision flow/logic
        "recommendation_summary": Optional[str],  # High-level summary
        
        # ===== Fields for content_category="drug_information" =====
        "drug_name": Optional[str],  # Drug name (generic or brand)
        "generic_name": Optional[str],  # Generic name
        "brand_names": Optional[List[str]],  # Brand names
        "drug_class": Optional[str],  # Drug class/pharmacological class
        "mechanism_of_action": Optional[str],  # Mechanism of action
        "indications": Optional[List[str]],  # Approved indications
        "contraindications": Optional[List[str]],  # Contraindications
        "warnings": Optional[List[str]],  # Warnings
        "precautions": Optional[List[str]],  # Precautions
        "adverse_effects": Optional[List[str]],  # Adverse effects/side effects
        "drug_interactions": Optional[List[Dict[str, Any]]],  # Drug interactions [{"drug": "...", "interaction_type": "...", "severity": "...", "description": "..."}]
        "dosage": Optional[Dict[str, Any]],  # Dosage information
        "administration_route": Optional[List[str]],  # Routes (e.g., "oral", "IV", "topical")
        "pregnancy_category": Optional[str],  # Pregnancy category
        "lactation": Optional[str],  # Lactation safety
        "overdose": Optional[str],  # Overdose information
        "storage": Optional[str],  # Storage requirements
        "rxcui": Optional[str],  # RxNorm code
        "ndc": Optional[List[str]],  # NDC codes
        "pharmacokinetics": Optional[Dict[str, Any]],  # PK details (absorption, metabolism, etc.)
        "pharmacodynamics": Optional[Dict[str, Any]],  # PD details
        
        # ===== Fields for content_category="educational_materials" =====
        "material_type": Optional[str],  # "textbook", "training_material", "educational_guide", "continuing_education", "course_material"
        "subject": Optional[str],  # Subject/topic
        "level": Optional[str],  # Educational level (e.g., "undergraduate", "graduate", "continuing_education")
        "authors": Optional[List[str]],  # Authors
        "publisher": Optional[str],  # Publisher
        "publication_date": Optional[str],  # Publication date
        "edition": Optional[str],  # Edition number
        "isbn": Optional[str],  # ISBN
        "chapters": Optional[List[Dict[str, Any]]],  # Chapter information
        "learning_objectives": Optional[List[str]],  # Learning objectives
        "target_audience": Optional[str],  # Target audience
        "section_summaries": Optional[List[Dict[str, Any]]],  # Summaries per section/chapter
        
        # ===== Fields for content_category="research_publications" =====
        "publication_type": Optional[str],  # "research_paper", "journal_article", "case_study", "meta_analysis", "systematic_review", "conference_proceeding"
        "authors": Optional[List[Dict[str, str]]],  # Authors [{"first_name": "...", "last_name": "...", "affiliation": "..."}]
        "affiliations": Optional[List[str]],  # Author affiliations
        "journal": Optional[str],  # Journal name
        "journal_volume": Optional[str],  # Volume
        "journal_issue": Optional[str],  # Issue
        "pages": Optional[str],  # Page numbers
        "publication_date": Optional[str],  # Publication date
        "abstract": Optional[str],  # Abstract
        "keywords": Optional[List[str]],  # Keywords
        "mesh_terms": Optional[List[str]],  # MeSH terms
        "research_methodology": Optional[str],  # Methodology (e.g., "randomized_controlled_trial", "cohort_study", "case_control")
        "study_type": Optional[str],  # Study type
        "sample_size": Optional[int],  # Sample size
        "findings": Optional[str],  # Key findings
        "conclusions": Optional[str],  # Conclusions
        "references": Optional[List[str]],  # References
        "citation": Optional[str],  # Full citation
        "pmid": Optional[str],  # PubMed ID
        "doi": Optional[str],  # Digital Object Identifier
        "abstract_sections": Optional[Dict[str, str]],  # Structured abstract sections
        "methods": Optional[str],  # Methods section text
        "results": Optional[str],  # Results section text
        "study_population": Optional[Dict[str, Any]],  # Population details
        "outcomes": Optional[List[Dict[str, Any]]],  # Outcomes and metrics
        "limitations": Optional[List[str]],  # Limitations
        
        # Case study specific
        "case_description": Optional[str],  # Case description
        "patient_demographics": Optional[Dict[str, Any]],  # Patient demographics (anonymized)
        "presentation": Optional[str],  # Case presentation
        "outcome": Optional[str],  # Outcome
        
        # Meta-analysis/Systematic review specific
        "included_studies": Optional[int],  # Number of included studies
        "search_strategy": Optional[str],  # Search strategy
        "inclusion_criteria": Optional[List[str]],  # Inclusion criteria
        "exclusion_criteria": Optional[List[str]],  # Exclusion criteria
        
        # ===== Fields for content_category="clinical_trials" =====
        "trial_id": Optional[str],  # Clinical trial identifier (e.g., NCT number)
        "trial_name": Optional[str],  # Trial name
        "trial_phase": Optional[str],  # "Phase_I", "Phase_II", "Phase_III", "Phase_IV"
        "trial_status": Optional[str],  # "recruiting", "active", "completed", "terminated", "suspended"
        "trial_type": Optional[str],  # "interventional", "observational", "expanded_access"
        "study_design": Optional[str],  # Study design
        "intervention": Optional[Dict[str, Any]],  # Intervention details
        "primary_outcome": Optional[str],  # Primary outcome measure
        "secondary_outcomes": Optional[List[str]],  # Secondary outcomes
        "eligibility_criteria": Optional[Dict[str, Any]],  # Inclusion/exclusion criteria
        "enrollment": Optional[int],  # Number of participants
        "start_date": Optional[str],  # Trial start date
        "completion_date": Optional[str],  # Expected/completed date
        "sponsor": Optional[str],  # Sponsor organization
        "principal_investigator": Optional[str],  # Principal investigator
        "locations": Optional[List[str]],  # Trial locations
        "results": Optional[Dict[str, Any]],  # Trial results if available
        "arms": Optional[List[Dict[str, Any]]],  # Trial arms with interventions
        "outcome_measures": Optional[List[Dict[str, Any]]],  # Detailed outcome measures
    }


def get_medical_conversations_schema() -> Dict[str, Any]:
    """
    Schema for medical_conversations collection.
    
    Used when upload_category = "medical-conversations"
    
    Content categories:
    - "patient_interactions": Patient-provider dialogues, telemedicine transcripts, clinical consultations, patient interviews
    - "provider_interactions": Provider consultations, call center transcripts
    
    Based on MEDICAL_DATA_CLASSIFICATIONS.md section 2.4
    """
    return {
        **COMMON_FIELDS,
        
        # Common fields for all conversations
        "conversation_date": Optional[str],  # ISO format datetime of conversation
        "conversation_type": Optional[str],  # "telemedicine", "in-person", "phone", "video", "chat", "email"
        "duration_seconds": Optional[int],  # Duration of conversation in seconds
        "participants": Optional[List[Dict[str, Any]]],  # [{"name": "...", "role": "...", "id": "..."}]
        "participant_roles": Optional[List[str]],  # List of roles (e.g., ["patient", "physician", "nurse"])
        "conversation": Optional[List[Dict[str, Any]]],  # [{"speaker": "...", "text": "...", "timestamp": "...", "turn_number": 1}]
        "summary": Optional[str],  # AI-generated summary of conversation
        "key_topics": Optional[List[str]],  # AI-extracted key topics discussed
        "sentiment": Optional[Dict[str, Any]],  # Sentiment analysis {"overall": "...", "by_speaker": {...}}
        "language": Optional[str],  # Language of conversation (ISO code)
        "conversation_segments": Optional[List[Dict[str, Any]]],  # Segment-level summaries/topics
        "conversation_actions": Optional[List[Dict[str, Any]]],  # Action items and follow-ups
        
        # ===== Fields for content_category="patient_interactions" =====
        "patient_id": Optional[str],  # Anonymized patient identifier
        "provider_id": Optional[str],  # Anonymized provider identifier
        "provider_specialty": Optional[str],  # Provider specialty
        "encounter_type": Optional[str],  # "consultation", "follow_up", "initial_visit", "emergency", "routine"
        "chief_complaint": Optional[str],  # Chief complaint discussed
        "symptoms": Optional[List[str]],  # Symptoms mentioned
        "diagnosis_discussed": Optional[List[str]],  # Diagnoses discussed
        "treatment_plan": Optional[str],  # Treatment plan discussed
        "medications_discussed": Optional[List[str]],  # Medications discussed
        "questions_asked": Optional[List[str]],  # Questions asked by patient
        "answers_provided": Optional[List[str]],  # Answers provided by provider
        "patient_concerns": Optional[List[str]],  # Patient concerns expressed
        "provider_recommendations": Optional[List[str]],  # Provider recommendations
        "follow_up_instructions": Optional[str],  # Follow-up instructions
        "consent_obtained": Optional[bool],  # Whether consent was obtained
        "informed_consent_topics": Optional[List[str]],  # Topics covered in informed consent
        "patient_goals": Optional[List[str]],  # Patient goals/preferences
        "education_provided": Optional[List[str]],  # Education topics provided
        
        # Telemedicine specific
        "platform": Optional[str],  # Telemedicine platform used
        "connection_quality": Optional[str],  # Connection quality ("excellent", "good", "poor")
        "technical_issues": Optional[List[str]],  # Technical issues encountered
        
        # ===== Fields for content_category="provider_interactions" =====
        "consultation_type": Optional[str],  # "provider_consultation", "case_discussion", "peer_review", "call_center"
        "consulting_provider": Optional[str],  # Anonymized consulting provider
        "requesting_provider": Optional[str],  # Anonymized requesting provider
        "case_summary": Optional[str],  # Summary of case being discussed
        "consultation_question": Optional[str],  # Question being asked
        "consultation_response": Optional[str],  # Response provided
        "recommendations_given": Optional[List[str]],  # Recommendations provided
        "urgency": Optional[str],  # Urgency level ("routine", "urgent", "emergent")
        "call_center_type": Optional[str],  # Type of call center interaction
        "call_reason": Optional[str],  # Reason for call
        "resolution": Optional[str],  # Resolution of the call
        "handoff_details": Optional[Dict[str, Any]],  # Handoff/escalation details
    }


def get_epidemiology_data_schema() -> Dict[str, Any]:
    """
    Schema for epidemiology_data collection.
    
    Used when upload_category = "epidemiology-data"
    
    Content categories:
    - "surveillance": Disease surveillance, outbreak data
    - "public_health_reports": Public health reports
    - "statistics": Population statistics, health trends, incidence/prevalence data
    
    Based on MEDICAL_DATA_CLASSIFICATIONS.md section 2.5
    """
    return {
        **COMMON_FIELDS,
        
        # Common fields for all epidemiology data
        "date": Optional[str],  # ISO format datetime
        "reporting_period": Optional[Dict[str, str]],  # {"start": "...", "end": "..."}
        "location": Optional[Dict[str, Any]],  # Geographic location {"country": "...", "state": "...", "county": "...", "city": "...", "coordinates": {...}}
        "disease": Optional[str],  # Disease name or condition
        "disease_code": Optional[str],  # ICD code for disease
        "population": Optional[Dict[str, Any]],  # Population demographics {"total": int, "age_groups": {...}, "gender": {...}, "ethnicity": {...}}
        "time_series": Optional[List[Dict[str, Any]]],  # Time-series points for metrics
        
        # ===== Fields for content_category="surveillance" =====
        "surveillance_type": Optional[str],  # "active", "passive", "syndromic", "sentinel"
        "surveillance_system": Optional[str],  # Name of surveillance system
        "case_definition": Optional[str],  # Case definition used
        "confirmed_cases": Optional[int],  # Number of confirmed cases
        "probable_cases": Optional[int],  # Number of probable cases
        "suspected_cases": Optional[int],  # Number of suspected cases
        "total_cases": Optional[int],  # Total cases
        "deaths": Optional[int],  # Number of deaths
        "hospitalizations": Optional[int],  # Number of hospitalizations
        "outbreak": Optional[bool],  # Whether this is an outbreak
        "outbreak_id": Optional[str],  # Outbreak identifier
        "outbreak_start_date": Optional[str],  # Outbreak start date
        "outbreak_end_date": Optional[str],  # Outbreak end date (if resolved)
        "transmission_mode": Optional[str],  # Mode of transmission
        "risk_factors": Optional[List[str]],  # Risk factors identified
        "control_measures": Optional[List[str]],  # Control measures implemented
        "alert_level": Optional[str],  # Alert level ("low", "moderate", "high", "critical")
        
        # ===== Fields for content_category="public_health_reports" =====
        "report_type": Optional[str],  # "weekly_report", "monthly_report", "annual_report", "advisory", "alert", "bulletin"
        "report_title": Optional[str],  # Report title
        "reporting_agency": Optional[str],  # Agency issuing report (e.g., "CDC", "WHO", "local_health_department")
        "report_number": Optional[str],  # Report number/identifier
        "report_date": Optional[str],  # Report publication date
        "report_period": Optional[Dict[str, str]],  # Period covered by report
        "executive_summary": Optional[str],  # Executive summary
        "key_findings": Optional[List[str]],  # Key findings
        "recommendations": Optional[List[str]],  # Public health recommendations
        "data_sources": Optional[List[str]],  # Data sources used
        "methodology": Optional[str],  # Methodology used
        "limitations": Optional[List[str]],  # Limitations of the report
        
        # ===== Fields for content_category="statistics" =====
        "statistic_type": Optional[str],  # "incidence", "prevalence", "mortality", "morbidity", "trend"
        "metrics": Optional[Dict[str, Any]],  # Detailed metrics
        # Common metrics:
        "incidence_rate": Optional[float],  # Incidence rate (per 100,000)
        "prevalence_rate": Optional[float],  # Prevalence rate (per 100,000)
        "mortality_rate": Optional[float],  # Mortality rate (per 100,000)
        "case_fatality_rate": Optional[float],  # Case fatality rate (percentage)
        "attack_rate": Optional[float],  # Attack rate (percentage)
        "relative_risk": Optional[float],  # Relative risk
        "odds_ratio": Optional[float],  # Odds ratio
        "confidence_interval": Optional[Dict[str, float]],  # {"lower": ..., "upper": ..., "level": "95%"}
        "p_value": Optional[float],  # P-value if applicable
        "trend": Optional[str],  # Trend direction ("increasing", "decreasing", "stable")
        "trend_period": Optional[str],  # Period for trend analysis
        "comparison_period": Optional[Dict[str, str]],  # Period being compared
        "demographic_breakdown": Optional[Dict[str, Any]],  # Breakdown by demographics
        "geographic_breakdown": Optional[Dict[str, Any]],  # Breakdown by geography
        "temporal_pattern": Optional[Dict[str, Any]],  # Temporal patterns identified
    }


# Schema mapping: upload category -> schema function
SCHEMA_MAP = {
    "medical-dictionaries": get_medical_dictionaries_schema,
    "clinical-data": get_clinical_data_schema,
    "reference-data": get_reference_data_schema,
    "medical-conversations": get_medical_conversations_schema,
    "epidemiology-data": get_epidemiology_data_schema,
}


def get_schema(upload_category: str) -> Dict[str, Any]:
    """
    Get schema for a given upload category.
    
    Args:
        upload_category: Upload category (e.g., "medical-dictionaries")
        
    Returns:
        Schema dictionary
    """
    schema_func = SCHEMA_MAP.get(upload_category)
    if not schema_func:
        raise ValueError(
            f"Unknown upload category: {upload_category}. "
            f"Valid categories: {list(SCHEMA_MAP.keys())}"
        )
    return schema_func()


def validate_document(upload_category: str, document: Dict[str, Any]) -> tuple:
    """
    Validate a document against its schema.
    
    Args:
        upload_category: Upload category
        document: Document to validate
        
    Returns:
        (is_valid, error_message)
    """
    schema = get_schema(upload_category)
    
    # Check required common fields
    required_fields = ["source_file", "upload_category", "primary_type", "secondary_type", "content_category"]
    for field in required_fields:
        if field not in document:
            return False, f"Missing required field: {field}"
    
    # Check metadata field
    if "metadata" not in document:
        return False, "Missing required field: metadata"
    
    # Validate primary_type
    valid_primary_types = ["structured", "unstructured_text", "semi_structured"]
    if document["primary_type"] not in valid_primary_types:
        return False, f"Invalid primary_type: {document['primary_type']}. Must be one of {valid_primary_types}"
    
    # Validate secondary_type matches collection
    expected_secondary_type = upload_category.replace("-", "_")
    if document["secondary_type"] != expected_secondary_type:
        return False, f"secondary_type '{document['secondary_type']}' does not match upload_category '{upload_category}'"
    
    # Validate content_category based on secondary_type
    valid_content_categories = {
        "medical_dictionaries": ["codes", "terminology"],
        "clinical_data": ["test_results", "reports", "clinical_notes"],
        "reference_data": ["guidelines_protocols", "drug_information", "educational_materials", "research_publications", "clinical_trials"],
        "medical_conversations": ["patient_interactions", "provider_interactions"],
        "epidemiology_data": ["surveillance", "public_health_reports", "statistics"],
    }
    
    if document["secondary_type"] in valid_content_categories:
        valid_categories = valid_content_categories[document["secondary_type"]]
        if document["content_category"] not in valid_categories:
            return False, f"Invalid content_category '{document['content_category']}' for secondary_type '{document['secondary_type']}'. Must be one of {valid_categories}"
    
    return True, None


def create_document_template(upload_category: str, source_file: str) -> Dict[str, Any]:
    """
    Create a document template with required fields populated.
    
    Args:
        upload_category: Upload category
        source_file: S3 key of source file
        
    Returns:
        Document template
    """
    schema = get_schema(upload_category)
    secondary_type = upload_category.replace("-", "_")
    
    template = {
        "source_file": source_file,
        "upload_category": upload_category,
        "primary_type": "unstructured_text",  # Default, will be updated by AI
        "secondary_type": secondary_type,
        "content_category": "general",  # Default, will be updated by AI
        "metadata": {
            "uploaded_at": datetime.now().isoformat(),
            "processed_at": datetime.now().isoformat(),
            "original_filename": source_file.split("/")[-1] if "/" in source_file else source_file,
            "extraction_confidence": 0.0,
        },
    }
    
    return template

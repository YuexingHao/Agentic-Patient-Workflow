"""Fake data generators for testing the Intelligence Layer.

This module generates realistic fake data for:
- User profiles
- Insurance plans with benefits
- Claims history
- Medical records

Uses the Faker library for realistic names, addresses, dates, etc.
"""

import uuid
import random
from datetime import date, timedelta
from faker import Faker

from ..models import (
    User,
    Gender,
    Insurance,
    Benefit,
    Claim,
    ClaimStatus,
    MedicalRecord,
    Condition,
    Medication,
    Allergy,
    Immunization,
    ConditionSeverity,
)


fake = Faker()


# ============================================================================
# Insurance Data
# ============================================================================

INSURANCE_CARRIERS = [
    "Blue Cross Blue Shield",
    "UnitedHealthcare",
    "Aetna",
    "Cigna",
    "Kaiser Permanente",
    "Humana",
    "Anthem",
]

PLAN_TYPES = ["PPO", "HMO", "EPO", "POS"]

PLAN_TEMPLATES = {
    "Bronze": {"deductible": 6500, "oop_max": 8700, "premium": 250},
    "Silver": {"deductible": 3500, "oop_max": 6250, "premium": 400},
    "Gold": {"deductible": 1500, "oop_max": 4500, "premium": 550},
    "Platinum": {"deductible": 500, "oop_max": 2500, "premium": 700},
}


def generate_benefits(reset_date: date = None) -> list[Benefit]:
    """Generate a list of insurance benefits."""
    if reset_date is None:
        # Default to end of current year
        reset_date = date(date.today().year, 12, 31)
    
    benefits = [
        Benefit(
            name="Dental Preventive",
            category="dental",
            annual_limit=1500.0,
            used_amount=random.uniform(0, 800),
            reset_date=reset_date,
            description="Cleanings, X-rays, and exams",
        ),
        Benefit(
            name="Vision Exam & Eyewear",
            category="vision",
            annual_limit=400.0,
            used_amount=random.uniform(0, 200),
            reset_date=reset_date,
            description="Annual eye exam and glasses/contacts allowance",
        ),
        Benefit(
            name="Mental Health",
            category="mental_health",
            annual_limit=2000.0,
            used_amount=random.uniform(0, 500),
            reset_date=reset_date,
            description="Therapy and counseling visits",
        ),
        Benefit(
            name="Preventive Care",
            category="preventive",
            annual_limit=0.0,  # Unlimited / 100% covered
            used_amount=0.0,
            reset_date=reset_date,
            description="Annual physicals, screenings, immunizations",
        ),
        Benefit(
            name="Chiropractic",
            category="chiropractic",
            annual_limit=1000.0,
            used_amount=random.uniform(0, 400),
            reset_date=reset_date,
            description="Up to 20 visits per year",
        ),
    ]
    
    return benefits


def generate_insurance(deductible_met_pct: float = 0.3) -> Insurance:
    """Generate a realistic insurance plan.
    
    Args:
        deductible_met_pct: Percentage of deductible already met (0-1).
    """
    carrier = random.choice(INSURANCE_CARRIERS)
    plan_type = random.choice(PLAN_TYPES)
    tier = random.choice(list(PLAN_TEMPLATES.keys()))
    template = PLAN_TEMPLATES[tier]
    
    deductible = template["deductible"]
    deductible_met = deductible * deductible_met_pct
    
    oop_max = template["oop_max"]
    oop_current = min(deductible_met * 0.8, oop_max * 0.4)
    
    return Insurance(
        plan_id=f"{carrier[:3].upper()}-{tier[0]}-{uuid.uuid4().hex[:6].upper()}",
        plan_name=f"{carrier} {tier} {plan_type}",
        carrier=carrier,
        plan_type=plan_type,
        deductible=deductible,
        deductible_met=deductible_met,
        out_of_pocket_max=oop_max,
        out_of_pocket_current=oop_current,
        benefits=generate_benefits(),
        in_network_providers=[],  # Would be populated from NPI registry
    )


# ============================================================================
# Claims Data
# ============================================================================

COMMON_PROCEDURES = [
    ("99213", "Office Visit (Est. Patient)", 150),
    ("99214", "Office Visit (Extended)", 200),
    ("99395", "Annual Physical (18-39)", 300),
    ("99396", "Annual Physical (40-64)", 350),
    ("36415", "Blood Draw", 25),
    ("80053", "Comprehensive Metabolic Panel", 45),
    ("85025", "Complete Blood Count (CBC)", 35),
    ("81001", "Urinalysis", 20),
    ("71046", "Chest X-Ray", 150),
    ("93000", "EKG", 85),
    ("90715", "Tdap Vaccine", 75),
    ("90471", "Immunization Administration", 25),
]

PROVIDER_NAMES = [
    "Dr. Sarah Chen",
    "Dr. Michael Johnson",
    "Dr. Emily Rodriguez",
    "Dr. James Wilson",
    "Dr. Lisa Park",
    "Valley Medical Center",
    "City Hospital",
    "LabCorp",
    "Quest Diagnostics",
]


def generate_claims(count: int = 10, include_errors: bool = True) -> list[Claim]:
    """Generate realistic claims history.
    
    Args:
        count: Number of claims to generate.
        include_errors: Whether to include some billing errors for testing.
    """
    claims = []
    today = date.today()
    
    for i in range(count):
        proc = random.choice(COMMON_PROCEDURES)
        proc_code, proc_desc, avg_cost = proc
        
        # Random date in past year
        days_ago = random.randint(1, 365)
        service_date = today - timedelta(days=days_ago)
        
        # Generate billing amounts
        billed_amount = avg_cost * random.uniform(0.8, 1.5)
        allowed_amount = billed_amount * random.uniform(0.6, 0.9)
        
        # Most claims are in-network
        is_in_network = random.random() > 0.1
        
        if is_in_network:
            patient_responsibility = allowed_amount * random.uniform(0.1, 0.3)
        else:
            # Out of network = higher patient cost
            patient_responsibility = billed_amount * random.uniform(0.4, 0.7)
        
        # Status
        if days_ago > 30:
            status = random.choices(
                [ClaimStatus.PAID, ClaimStatus.DENIED],
                weights=[0.9, 0.1]
            )[0]
        else:
            status = random.choices(
                [ClaimStatus.PENDING, ClaimStatus.APPROVED],
                weights=[0.3, 0.7]
            )[0]
        
        claims.append(Claim(
            claim_id=f"CLM-{uuid.uuid4().hex[:8].upper()}",
            date_of_service=service_date,
            provider_npi=fake.numerify("##########"),
            provider_name=random.choice(PROVIDER_NAMES),
            procedure_code=proc_code,
            procedure_description=proc_desc,
            billed_amount=round(billed_amount, 2),
            allowed_amount=round(allowed_amount, 2),
            patient_responsibility=round(patient_responsibility, 2),
            status=status,
            is_in_network=is_in_network,
        ))
    
    # Add some billing errors for testing
    if include_errors and len(claims) >= 2:
        # Add a duplicate charge (same procedure, same provider, close dates)
        original = claims[0]
        duplicate = Claim(
            claim_id=f"CLM-{uuid.uuid4().hex[:8].upper()}",
            date_of_service=original.date_of_service + timedelta(days=random.randint(1, 2)),
            provider_npi=original.provider_npi,
            provider_name=original.provider_name,
            procedure_code=original.procedure_code,
            procedure_description=original.procedure_description,
            billed_amount=original.billed_amount,
            allowed_amount=original.allowed_amount,
            patient_responsibility=original.patient_responsibility,
            status=original.status,
            is_in_network=original.is_in_network,
        )
        claims.append(duplicate)
    
    return claims


# ============================================================================
# Medical Record Data
# ============================================================================

COMMON_CONDITIONS = [
    ("Type 2 Diabetes", "E11.9", ConditionSeverity.MODERATE),
    ("Essential Hypertension", "I10", ConditionSeverity.MILD),
    ("Hyperlipidemia", "E78.5", ConditionSeverity.MILD),
    ("Anxiety Disorder", "F41.1", ConditionSeverity.MODERATE),
    ("Depression", "F32.9", ConditionSeverity.MODERATE),
    ("Asthma", "J45.909", ConditionSeverity.MILD),
    ("GERD", "K21.0", ConditionSeverity.MILD),
    ("Hypothyroidism", "E03.9", ConditionSeverity.MILD),
    ("Osteoarthritis", "M19.90", ConditionSeverity.MODERATE),
    ("Chronic Back Pain", "M54.5", ConditionSeverity.MODERATE),
]

COMMON_MEDICATIONS = [
    ("Metformin 500mg", "Twice daily", False),
    ("Lisinopril 10mg", "Once daily", True),
    ("Atorvastatin 20mg", "Once daily at bedtime", True),
    ("Lipitor 20mg", "Once daily at bedtime", False),  # Brand name version
    ("Omeprazole 20mg", "Once daily before breakfast", True),
    ("Nexium 40mg", "Once daily", False),  # Brand name
    ("Sertraline 50mg", "Once daily", True),
    ("Levothyroxine 50mcg", "Once daily on empty stomach", True),
    ("Albuterol Inhaler", "As needed for breathing", True),
    ("Gabapentin 300mg", "Three times daily", True),
]

COMMON_ALLERGIES = [
    ("Penicillin", "Anaphylaxis", "severe"),
    ("Sulfa drugs", "Rash, hives", "moderate"),
    ("Aspirin", "GI bleeding", "moderate"),
    ("Latex", "Contact dermatitis", "mild"),
    ("Shellfish", "Swelling, difficulty breathing", "severe"),
    ("Peanuts", "Anaphylaxis", "severe"),
    ("Ibuprofen", "Stomach upset", "mild"),
]


def generate_medical_record(
    num_conditions: int = 2,
    num_medications: int = 3,
    num_allergies: int = 1,
    age: int = 40,
) -> MedicalRecord:
    """Generate a realistic medical record.
    
    Args:
        num_conditions: Number of conditions to include.
        num_medications: Number of medications to include.
        num_allergies: Number of allergies to include.
        age: User's age (affects some defaults).
    """
    today = date.today()
    
    # Generate conditions
    conditions = []
    selected_conditions = random.sample(COMMON_CONDITIONS, min(num_conditions, len(COMMON_CONDITIONS)))
    for name, icd10, severity in selected_conditions:
        onset_years_ago = random.randint(1, min(10, age - 20)) if age > 25 else 1
        conditions.append(Condition(
            name=name,
            icd10_code=icd10,
            onset_date=today - timedelta(days=onset_years_ago * 365),
            severity=severity,
            is_active=True,
        ))
    
    # Generate medications
    medications = []
    selected_meds = random.sample(COMMON_MEDICATIONS, min(num_medications, len(COMMON_MEDICATIONS)))
    for name, frequency, is_generic in selected_meds:
        start_months_ago = random.randint(1, 24)
        medications.append(Medication(
            name=name,
            dosage=name.split()[-1] if "mg" in name or "mcg" in name else "standard",
            frequency=frequency,
            prescriber_npi=fake.numerify("##########"),
            start_date=today - timedelta(days=start_months_ago * 30),
            is_generic=is_generic,
        ))
    
    # Generate allergies
    allergies = []
    selected_allergies = random.sample(COMMON_ALLERGIES, min(num_allergies, len(COMMON_ALLERGIES)))
    for allergen, reaction, severity in selected_allergies:
        allergies.append(Allergy(
            allergen=allergen,
            reaction=reaction,
            severity=severity,
        ))
    
    # Generate immunizations
    immunizations = [
        Immunization(
            vaccine_name="Influenza (Flu Shot)",
            date_given=today - timedelta(days=random.randint(60, 400)),
            next_due_date=today + timedelta(days=random.randint(-30, 180)),
        ),
        Immunization(
            vaccine_name="COVID-19 Booster",
            date_given=today - timedelta(days=random.randint(180, 500)),
            next_due_date=today + timedelta(days=random.randint(-60, 120)),
        ),
        Immunization(
            vaccine_name="Tdap",
            date_given=today - timedelta(days=random.randint(365, 3650)),
            next_due_date=today + timedelta(days=random.randint(365, 3650)),
        ),
    ]
    
    # Last physical
    last_physical_months_ago = random.randint(6, 18)
    last_physical = today - timedelta(days=last_physical_months_ago * 30)
    
    return MedicalRecord(
        conditions=conditions,
        medications=medications,
        allergies=allergies,
        immunizations=immunizations,
        last_physical_date=last_physical,
    )


# ============================================================================
# User Generation
# ============================================================================

def generate_user(
    user_id: str = None,
    age: int = None,
    gender: Gender = None,
    zip_code: str = None,
) -> User:
    """Generate a realistic user profile.
    
    Args:
        user_id: Optional user ID (generated if not provided).
        age: Optional age (random 25-70 if not provided).
        gender: Optional gender (random if not provided).
        zip_code: Optional ZIP code (random if not provided).
    """
    if user_id is None:
        user_id = f"user-{uuid.uuid4().hex[:8]}"
    
    if age is None:
        age = random.randint(25, 70)
    
    if gender is None:
        gender = random.choice([Gender.MALE, Gender.FEMALE])
    
    if zip_code is None:
        zip_code = fake.zipcode()
    
    # Calculate date of birth from age
    today = date.today()
    birth_year = today.year - age
    dob = date(birth_year, random.randint(1, 12), random.randint(1, 28))
    
    return User(
        user_id=user_id,
        first_name=fake.first_name_male() if gender == Gender.MALE else fake.first_name_female(),
        last_name=fake.last_name(),
        date_of_birth=dob,
        gender=gender,
        zip_code=zip_code,
        insurance=generate_insurance(),
        medical_record=generate_medical_record(age=age),
        claims_history=generate_claims(),
    )


def generate_sample_user() -> User:
    """Generate a sample user with interesting data for testing all scanners.
    
    This creates a user designed to trigger multiple recommendation types:
    - Brand-name medications (for price arbitrage)
    - Unused benefits near expiration
    - Duplicate billing errors
    - Overdue preventive care
    """
    today = date.today()
    
    # Create a 52-year-old woman (eligible for multiple screenings)
    user = User(
        user_id="sample-user-1",
        first_name="Sarah",
        last_name="Johnson",
        date_of_birth=date(1973, 6, 15),
        gender=Gender.FEMALE,
        zip_code="94102",  # San Francisco
        insurance=Insurance(
            plan_id="BCBS-G-A1B2C3",
            plan_name="Blue Cross Blue Shield Gold PPO",
            carrier="Blue Cross Blue Shield",
            plan_type="PPO",
            deductible=1500.0,
            deductible_met=1200.0,
            out_of_pocket_max=4500.0,
            out_of_pocket_current=1800.0,
            benefits=[
                Benefit(
                    name="Dental Preventive",
                    category="dental",
                    annual_limit=1500.0,
                    used_amount=150.0,  # Lots remaining
                    reset_date=date(today.year, 12, 31),
                    description="Cleanings, X-rays, and exams",
                ),
                Benefit(
                    name="Vision Exam & Eyewear",
                    category="vision",
                    annual_limit=400.0,
                    used_amount=0.0,  # Completely unused
                    reset_date=date(today.year, 12, 31),
                    description="Annual eye exam and glasses/contacts",
                ),
                Benefit(
                    name="Mental Health",
                    category="mental_health",
                    annual_limit=2000.0,
                    used_amount=400.0,
                    reset_date=date(today.year, 12, 31),
                    description="Therapy visits",
                ),
            ],
        ),
        medical_record=MedicalRecord(
            conditions=[
                Condition(
                    name="Type 2 Diabetes",
                    icd10_code="E11.9",
                    onset_date=date(2019, 3, 1),
                    severity=ConditionSeverity.MODERATE,
                    is_active=True,
                ),
                Condition(
                    name="Hyperlipidemia",
                    icd10_code="E78.5",
                    onset_date=date(2018, 6, 1),
                    severity=ConditionSeverity.MILD,
                    is_active=True,
                ),
            ],
            medications=[
                Medication(
                    name="Metformin 500mg",
                    dosage="500mg",
                    frequency="Twice daily",
                    is_generic=True,
                ),
                Medication(
                    name="Lipitor 20mg",  # Brand name - should trigger generic suggestion
                    dosage="20mg",
                    frequency="Once daily at bedtime",
                    is_generic=False,
                ),
                Medication(
                    name="Nexium 40mg",  # Brand name - should trigger generic suggestion
                    dosage="40mg",
                    frequency="Once daily",
                    is_generic=False,
                ),
            ],
            allergies=[
                Allergy(
                    allergen="Penicillin",
                    reaction="Rash",
                    severity="moderate",
                ),
            ],
            immunizations=[
                Immunization(
                    vaccine_name="Influenza",
                    date_given=today - timedelta(days=400),  # Overdue for flu shot
                    next_due_date=today - timedelta(days=30),
                ),
                Immunization(
                    vaccine_name="COVID-19",
                    date_given=today - timedelta(days=500),
                    next_due_date=today - timedelta(days=120),
                ),
            ],
            last_physical_date=today - timedelta(days=450),  # Overdue for physical
        ),
        claims_history=[
            # Normal claim
            Claim(
                claim_id="CLM-001",
                date_of_service=today - timedelta(days=60),
                provider_npi="1234567890",
                provider_name="Dr. Emily Rodriguez",
                procedure_code="99214",
                procedure_description="Office Visit (Extended)",
                billed_amount=250.0,
                allowed_amount=180.0,
                patient_responsibility=45.0,
                status=ClaimStatus.PAID,
                is_in_network=True,
            ),
            # Duplicate charges (billing error)
            Claim(
                claim_id="CLM-002",
                date_of_service=today - timedelta(days=30),
                provider_npi="9876543210",
                provider_name="LabCorp",
                procedure_code="80053",
                procedure_description="Comprehensive Metabolic Panel",
                billed_amount=95.0,
                allowed_amount=65.0,
                patient_responsibility=15.0,
                status=ClaimStatus.PAID,
                is_in_network=True,
            ),
            Claim(
                claim_id="CLM-003",
                date_of_service=today - timedelta(days=28),  # 2 days later - suspicious!
                provider_npi="9876543210",  # Same provider
                provider_name="LabCorp",
                procedure_code="80053",  # Same procedure
                procedure_description="Comprehensive Metabolic Panel",
                billed_amount=95.0,
                allowed_amount=65.0,
                patient_responsibility=15.0,
                status=ClaimStatus.PAID,
                is_in_network=True,
            ),
            # Out-of-network charge
            Claim(
                claim_id="CLM-004",
                date_of_service=today - timedelta(days=45),
                provider_npi="5555555555",
                provider_name="Specialist Medical Group",
                procedure_code="99215",
                procedure_description="Office Visit (Complex)",
                billed_amount=450.0,
                allowed_amount=275.0,
                patient_responsibility=320.0,
                status=ClaimStatus.PAID,
                is_in_network=False,  # Out of network
            ),
            # Denied claim
            Claim(
                claim_id="CLM-005",
                date_of_service=today - timedelta(days=90),
                provider_npi="1111111111",
                provider_name="Physical Therapy Associates",
                procedure_code="97110",
                procedure_description="Therapeutic Exercises",
                billed_amount=350.0,
                allowed_amount=200.0,
                patient_responsibility=350.0,
                status=ClaimStatus.DENIED,
                is_in_network=True,
            ),
        ],
    )
    
    return user

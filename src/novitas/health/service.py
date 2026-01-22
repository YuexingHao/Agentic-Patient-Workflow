"""Health profile service for extracting and managing medical records.

Extracts structured health information from chat conversations and maintains
a comprehensive health profile for each user.
"""

from datetime import datetime
from beanie import PydanticObjectId

from ..db.models import User
from ..api.errors import NotFoundError, DatabaseError


# Keywords for extracting health information from conversations
SYMPTOM_KEYWORDS = [
    "headache", "pain", "ache", "fever", "cough", "fatigue", "tired",
    "nausea", "dizzy", "dizziness", "sore", "swelling", "rash", "itch",
    "numbness", "tingling", "weakness", "shortness of breath", "chest pain",
    "stomach", "back pain", "joint pain", "migraine", "insomnia", "anxiety",
    "depression", "stress", "allergies", "congestion", "runny nose"
]

CONDITION_KEYWORDS = [
    "diabetes", "hypertension", "high blood pressure", "asthma", "arthritis",
    "heart disease", "thyroid", "cholesterol", "obesity", "depression",
    "anxiety disorder", "copd", "cancer", "epilepsy", "fibromyalgia",
    "ibs", "crohn", "ulcer", "gerd", "acid reflux", "anemia"
]

MEDICATION_KEYWORDS = [
    "taking", "medication", "medicine", "prescription", "pill", "tablet",
    "dose", "mg", "insulin", "antibiotic", "painkiller", "aspirin",
    "ibuprofen", "tylenol", "metformin", "lisinopril", "lipitor", "nexium"
]

ALLERGY_KEYWORDS = [
    "allergic", "allergy", "allergies", "reaction", "intolerant",
    "penicillin", "peanut", "shellfish", "latex", "sulfa"
]


def extract_health_info(message: str) -> dict:
    """Extract structured health information from a chat message.

    Returns a dict with extracted symptoms, conditions, medications, allergies.
    """
    message_lower = message.lower()
    extracted = {
        "symptoms": [],
        "conditions": [],
        "medications": [],
        "allergies": [],
        "timestamp": datetime.utcnow().isoformat()
    }

    # Extract symptoms
    for symptom in SYMPTOM_KEYWORDS:
        if symptom in message_lower:
            if symptom not in extracted["symptoms"]:
                extracted["symptoms"].append(symptom)

    # Extract conditions
    for condition in CONDITION_KEYWORDS:
        if condition in message_lower:
            if condition not in extracted["conditions"]:
                extracted["conditions"].append(condition)

    # Extract allergies
    for allergy in ALLERGY_KEYWORDS:
        if allergy in message_lower:
            # Try to find what they're allergic to
            extracted["allergies"].append(allergy)

    # Check for medication mentions
    for med in MEDICATION_KEYWORDS:
        if med in message_lower:
            extracted["medications"].append(f"Mentioned: {med}")
            break

    return extracted


def merge_health_data(existing: dict | None, new_data: dict) -> dict:
    """Merge new health data into existing health record."""
    if not existing:
        existing = {
            "symptoms": [],
            "conditions": [],
            "medications": [],
            "allergies": [],
            "notes": [],
            "last_updated": None
        }

    # Merge lists without duplicates
    for key in ["symptoms", "conditions", "medications", "allergies"]:
        existing_items = set(existing.get(key, []))
        new_items = set(new_data.get(key, []))
        existing[key] = list(existing_items | new_items)

    existing["last_updated"] = datetime.utcnow().isoformat()

    return existing


async def update_user_health_record(user_id: str, extracted_data: dict) -> dict:
    """Update user's health record with newly extracted data."""
    try:
        user = await User.get(PydanticObjectId(user_id))
    except Exception as e:
        raise DatabaseError(f"Failed to fetch user health record: {e}")

    if not user:
        raise NotFoundError("User", user_id)

    # Merge with existing record
    updated_record = merge_health_data(user.medical_record, extracted_data)
    user.medical_record = updated_record

    await user.save()

    return updated_record


async def get_user_health_profile(user_id: str) -> dict:
    """Get comprehensive health profile for a user."""
    try:
        user = await User.get(PydanticObjectId(user_id))
    except Exception as e:
        raise DatabaseError(f"Failed to fetch user health profile: {e}")

    if not user:
        raise NotFoundError("User", user_id)

    # Build comprehensive profile
    profile = {
        "user_id": str(user.id),
        "name": f"{user.first_name} {user.last_name}",
        "email": user.email,
        "date_of_birth": user.date_of_birth,
        "gender": user.gender,
        "zip_code": user.zip_code,
        "insurance": user.insurance_data or {},
        "medical_record": user.medical_record or {
            "symptoms": [],
            "conditions": [],
            "medications": [],
            "allergies": [],
            "notes": []
        },
        "onboarding_completed": user.onboarding_completed,
        "member_since": user.created_at.isoformat() if user.created_at else None
    }

    return profile


async def add_health_note(user_id: str, note: str, category: str = "general") -> dict:
    """Add a manual note to user's health record."""
    try:
        user = await User.get(PydanticObjectId(user_id))
    except Exception as e:
        raise DatabaseError(f"Failed to fetch user for health note: {e}")

    if not user:
        raise NotFoundError("User", user_id)

    record = user.medical_record or {
        "symptoms": [],
        "conditions": [],
        "medications": [],
        "allergies": [],
        "notes": []
    }

    record["notes"] = record.get("notes", [])
    record["notes"].append({
        "text": note,
        "category": category,
        "created_at": datetime.utcnow().isoformat()
    })
    record["last_updated"] = datetime.utcnow().isoformat()

    user.medical_record = record
    await user.save()

    return record

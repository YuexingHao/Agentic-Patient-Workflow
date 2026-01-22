"""Health profile API router."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Optional

from ..auth.router import get_current_user
from ..db.models import User
from .service import (
    get_user_health_profile,
    add_health_note
)


router = APIRouter(prefix="/health", tags=["health"])


# ============================================================================
# Pydantic Schemas
# ============================================================================

class HealthProfileResponse(BaseModel):
    """Full health profile response."""
    user_id: str
    name: str
    email: str
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    zip_code: Optional[str] = None
    insurance: dict = {}
    medical_record: dict = {}
    onboarding_completed: bool = False
    member_since: Optional[str] = None


class UpdateProfileRequest(BaseModel):
    """Request to update profile info."""
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    zip_code: Optional[str] = None


class UpdateMedicalRequest(BaseModel):
    """Request to update medical record."""
    symptoms: Optional[list[str]] = None
    conditions: Optional[list[str]] = None
    medications: Optional[list[str]] = None
    allergies: Optional[list[str]] = None


class AddNoteRequest(BaseModel):
    """Request to add a health note."""
    note: str
    category: str = "general"


class InsuranceUpdateRequest(BaseModel):
    """Request to update insurance info."""
    plan_name: Optional[str] = None
    carrier: Optional[str] = None
    member_id: Optional[str] = None
    group_number: Optional[str] = None
    deductible: Optional[float] = None
    deductible_met: Optional[float] = None
    out_of_pocket_max: Optional[float] = None


# ============================================================================
# API Endpoints
# ============================================================================

@router.get("/profile", response_model=HealthProfileResponse)
async def get_profile(current_user: User = Depends(get_current_user)):
    """Get current user's health profile."""
    profile = await get_user_health_profile(str(current_user.id))
    return profile


@router.patch("/profile")
async def update_profile(
    request: UpdateProfileRequest,
    current_user: User = Depends(get_current_user)
):
    """Update user's basic profile info."""
    if request.date_of_birth:
        current_user.date_of_birth = request.date_of_birth
    if request.gender:
        current_user.gender = request.gender
    if request.zip_code:
        current_user.zip_code = request.zip_code

    await current_user.save()

    return {"status": "updated", "message": "Profile updated successfully"}


@router.get("/medical-record")
async def get_medical_record(current_user: User = Depends(get_current_user)):
    """Get user's medical record."""
    return current_user.medical_record or {
        "symptoms": [],
        "conditions": [],
        "medications": [],
        "allergies": [],
        "notes": []
    }


@router.patch("/medical-record")
async def update_medical_record(
    request: UpdateMedicalRequest,
    current_user: User = Depends(get_current_user)
):
    """Update user's medical record."""
    record = current_user.medical_record or {
        "symptoms": [],
        "conditions": [],
        "medications": [],
        "allergies": [],
        "notes": []
    }

    if request.symptoms is not None:
        record["symptoms"] = request.symptoms
    if request.conditions is not None:
        record["conditions"] = request.conditions
    if request.medications is not None:
        record["medications"] = request.medications
    if request.allergies is not None:
        record["allergies"] = request.allergies

    current_user.medical_record = record
    await current_user.save()

    return {"status": "updated", "medical_record": record}


@router.post("/medical-record/note")
async def add_note(
    request: AddNoteRequest,
    current_user: User = Depends(get_current_user)
):
    """Add a note to medical record."""
    updated_record = await add_health_note(
        str(current_user.id), request.note, request.category
    )
    return {"status": "added", "medical_record": updated_record}


@router.get("/insurance")
async def get_insurance(current_user: User = Depends(get_current_user)):
    """Get user's insurance info."""
    return current_user.insurance_data or {}


@router.patch("/insurance")
async def update_insurance(
    request: InsuranceUpdateRequest,
    current_user: User = Depends(get_current_user)
):
    """Update user's insurance info."""
    insurance = current_user.insurance_data or {}

    update_data = request.model_dump(exclude_none=True)
    insurance.update(update_data)

    current_user.insurance_data = insurance
    await current_user.save()

    return {"status": "updated", "insurance": insurance}


@router.post("/complete-onboarding")
async def complete_onboarding(current_user: User = Depends(get_current_user)):
    """Mark user's onboarding as complete."""
    current_user.onboarding_completed = True
    await current_user.save()

    return {"status": "completed", "onboarding_completed": True}

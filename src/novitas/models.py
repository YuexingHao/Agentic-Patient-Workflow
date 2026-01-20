"""Data models for the Novitas Intelligence Layer."""

from datetime import date, datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


# ============================================================================
# Enums
# ============================================================================

class Gender(str, Enum):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"


class ClaimStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    DENIED = "denied"
    PAID = "paid"


class CardPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class CardType(str, Enum):
    PRICE_ARBITRAGE = "price_arbitrage"
    BENEFIT_DISCOVERY = "benefit_discovery"
    ERROR_DETECTION = "error_detection"
    PREVENTIVE_CARE = "preventive_care"


class ConditionSeverity(str, Enum):
    MILD = "mild"
    MODERATE = "moderate"
    SEVERE = "severe"


# ============================================================================
# Insurance & Benefits
# ============================================================================

class Benefit(BaseModel):
    """An individual insurance benefit."""
    name: str
    category: str  # dental, vision, preventive, mental_health, etc.
    annual_limit: float
    used_amount: float = 0.0
    reset_date: date
    description: Optional[str] = None
    
    @property
    def remaining(self) -> float:
        return max(0, self.annual_limit - self.used_amount)
    
    @property
    def usage_percentage(self) -> float:
        if self.annual_limit == 0:
            return 0
        return (self.used_amount / self.annual_limit) * 100


class Insurance(BaseModel):
    """User's insurance plan details."""
    plan_id: str
    plan_name: str
    carrier: str
    plan_type: str  # HMO, PPO, EPO, etc.
    deductible: float
    deductible_met: float = 0.0
    out_of_pocket_max: float
    out_of_pocket_current: float = 0.0
    benefits: list[Benefit] = Field(default_factory=list)
    in_network_providers: list[str] = Field(default_factory=list)  # NPI numbers


class Claim(BaseModel):
    """A healthcare claim."""
    claim_id: str
    date_of_service: date
    provider_npi: str
    provider_name: str
    procedure_code: str
    procedure_description: str
    billed_amount: float
    allowed_amount: float
    patient_responsibility: float
    status: ClaimStatus
    is_in_network: bool = True


# ============================================================================
# Medical Records
# ============================================================================

class Condition(BaseModel):
    """A medical condition."""
    name: str
    icd10_code: str
    onset_date: Optional[date] = None
    severity: ConditionSeverity = ConditionSeverity.MODERATE
    is_active: bool = True


class Medication(BaseModel):
    """A current medication."""
    name: str
    dosage: str
    frequency: str
    prescriber_npi: Optional[str] = None
    start_date: Optional[date] = None
    is_generic: bool = False


class Allergy(BaseModel):
    """An allergy or adverse reaction."""
    allergen: str
    reaction: str
    severity: str  # mild, moderate, severe, life-threatening


class Immunization(BaseModel):
    """An immunization record."""
    vaccine_name: str
    date_given: date
    next_due_date: Optional[date] = None


class MedicalRecord(BaseModel):
    """User's medical record summary."""
    conditions: list[Condition] = Field(default_factory=list)
    medications: list[Medication] = Field(default_factory=list)
    allergies: list[Allergy] = Field(default_factory=list)
    immunizations: list[Immunization] = Field(default_factory=list)
    last_physical_date: Optional[date] = None


# ============================================================================
# Provider
# ============================================================================

class ProviderAddress(BaseModel):
    """Provider address from NPI registry."""
    address_1: str
    address_2: Optional[str] = None
    city: str
    state: str
    postal_code: str
    telephone_number: Optional[str] = None


class Provider(BaseModel):
    """Healthcare provider from NPI registry."""
    npi: str
    name: str
    credential: Optional[str] = None
    specialty: Optional[str] = None
    taxonomy_code: Optional[str] = None
    address: Optional[ProviderAddress] = None
    enumeration_date: Optional[date] = None
    is_organization: bool = False
    
    # Pricing data (from fake data or future integration)
    average_cost: Optional[float] = None
    quality_rating: Optional[float] = None  # 1-5 stars


# ============================================================================
# User
# ============================================================================

class User(BaseModel):
    """User profile with health context."""
    user_id: str
    first_name: str
    last_name: str
    date_of_birth: date
    gender: Gender
    zip_code: str
    insurance: Optional[Insurance] = None
    medical_record: MedicalRecord = Field(default_factory=MedicalRecord)
    claims_history: list[Claim] = Field(default_factory=list)
    
    @property
    def age(self) -> int:
        today = date.today()
        return today.year - self.date_of_birth.year - (
            (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day)
        )


# ============================================================================
# Recommendation Cards (Output)
# ============================================================================

class ActionButton(BaseModel):
    """An action the user can take."""
    label: str
    action_type: str  # "book", "call", "view", "dismiss"
    action_data: dict = Field(default_factory=dict)


class RecommendationCard(BaseModel):
    """A recommendation card for the health feed."""
    card_id: str
    card_type: CardType
    title: str
    description: str
    priority: CardPriority
    icon: str  # emoji or icon name
    potential_savings: Optional[float] = None
    actions: list[ActionButton] = Field(default_factory=list)
    metadata: dict = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None

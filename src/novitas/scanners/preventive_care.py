"""Preventive Care Scanner - Recommend preventive care based on health profile."""

import uuid
from datetime import date
from dateutil.relativedelta import relativedelta
from typing import Any

from ..models import (
    User,
    RecommendationCard,
    CardType,
    CardPriority,
    ActionButton,
    Gender,
)
from .base import Scanner


# Preventive care schedules by age and gender
PREVENTIVE_CARE_SCHEDULE = {
    "annual_physical": {
        "name": "Annual Wellness Visit",
        "description": "Comprehensive health checkup with your doctor",
        "frequency_months": 12,
        "min_age": 18,
        "max_age": 999,
        "gender": None,  # All genders
        "coverage": "Usually 100% covered by insurance",
    },
    "mammogram": {
        "name": "Mammogram",
        "description": "Breast cancer screening",
        "frequency_months": 12,
        "min_age": 40,
        "max_age": 74,
        "gender": Gender.FEMALE,
        "coverage": "100% covered under ACA for women 40+",
    },
    "colonoscopy": {
        "name": "Colonoscopy",
        "description": "Colon cancer screening",
        "frequency_months": 120,  # Every 10 years
        "min_age": 45,
        "max_age": 75,
        "gender": None,
        "coverage": "100% covered as preventive care",
    },
    "pap_smear": {
        "name": "Pap Smear / Cervical Screening",
        "description": "Cervical cancer screening",
        "frequency_months": 36,  # Every 3 years
        "min_age": 21,
        "max_age": 65,
        "gender": Gender.FEMALE,
        "coverage": "100% covered under ACA",
    },
    "prostate_screening": {
        "name": "Prostate Screening (PSA)",
        "description": "Prostate cancer screening",
        "frequency_months": 12,
        "min_age": 50,
        "max_age": 70,
        "gender": Gender.MALE,
        "coverage": "Coverage varies, discuss with doctor",
    },
    "skin_check": {
        "name": "Skin Cancer Screening",
        "description": "Full body skin examination",
        "frequency_months": 12,
        "min_age": 30,
        "max_age": 999,
        "gender": None,
        "coverage": "Usually covered with copay",
    },
    "eye_exam": {
        "name": "Eye Exam",
        "description": "Comprehensive vision and eye health check",
        "frequency_months": 24,
        "min_age": 18,
        "max_age": 64,
        "gender": None,
        "coverage": "Check your vision benefit",
    },
    "dental_cleaning": {
        "name": "Dental Cleaning",
        "description": "Professional teeth cleaning and oral exam",
        "frequency_months": 6,
        "min_age": 18,
        "max_age": 999,
        "gender": None,
        "coverage": "Usually 100% covered by dental insurance",
    },
}

# Immunization schedules
IMMUNIZATION_SCHEDULE = {
    "flu": {
        "name": "Flu Shot",
        "description": "Annual influenza vaccination",
        "frequency_months": 12,
        "season_start_month": 9,  # September
        "season_end_month": 3,    # March
        "min_age": 6,
        "coverage": "100% covered as preventive care",
    },
    "covid": {
        "name": "COVID-19 Booster",
        "description": "Updated COVID-19 vaccination",
        "frequency_months": 12,
        "season_start_month": 9,
        "season_end_month": 3,
        "min_age": 6,
        "coverage": "Usually 100% covered",
    },
    "shingles": {
        "name": "Shingles Vaccine (Shingrix)",
        "description": "Two-dose shingles prevention vaccine",
        "frequency_months": None,  # One-time (with 2 doses)
        "min_age": 50,
        "coverage": "Covered under Part D or pharmacy benefit",
    },
    "tdap": {
        "name": "Tdap Booster",
        "description": "Tetanus, diphtheria, and pertussis booster",
        "frequency_months": 120,  # Every 10 years
        "min_age": 18,
        "coverage": "100% covered as preventive care",
    },
    "pneumonia": {
        "name": "Pneumococcal Vaccine",
        "description": "Pneumonia prevention for high-risk individuals",
        "frequency_months": None,  # One-time for most
        "min_age": 65,
        "coverage": "100% covered for adults 65+",
    },
}


class PreventiveCareScanner(Scanner):
    """
    Scans for preventive care recommendations.
    
    This scanner:
    - Checks when last preventive exams were done
    - Recommends age/gender-appropriate screenings
    - Suggests immunizations based on schedule
    - Prioritizes based on overdue status
    """
    
    @property
    def name(self) -> str:
        return "Preventive Care Scanner"
    
    @property
    def description(self) -> str:
        return "Recommend preventive screenings and immunizations"
    
    async def scan(self, user: User) -> list[RecommendationCard]:
        cards = []
        
        # Check preventive care schedules
        cards.extend(self._check_preventive_care(user))
        
        # Check immunization schedules
        cards.extend(self._check_immunizations(user))
        
        return cards
    
    def _check_preventive_care(self, user: User) -> list[RecommendationCard]:
        """Check if user is due for preventive care screenings."""
        cards = []
        today = date.today()
        
        for care_id, care in PREVENTIVE_CARE_SCHEDULE.items():
            # Check age eligibility
            if not (care["min_age"] <= user.age <= care["max_age"]):
                continue
            
            # Check gender eligibility
            if care["gender"] is not None and care["gender"] != user.gender:
                continue
            
            # Check last physical for annual visit
            if care_id == "annual_physical":
                last_date = user.medical_record.last_physical_date
            else:
                # For other screenings, we'd look at claims history or medical records
                # For now, simulate by checking if similar procedure exists
                last_date = None
            
            # Determine if due
            is_due = False
            months_overdue = 0
            
            if last_date is None:
                # Never had this screening, recommend it
                is_due = True
            else:
                due_date = last_date + relativedelta(months=care["frequency_months"])
                if today >= due_date:
                    is_due = True
                    months_overdue = (today.year - due_date.year) * 12 + (today.month - due_date.month)
            
            if is_due:
                # Determine priority based on how overdue
                if months_overdue > 6:
                    priority = CardPriority.HIGH
                elif months_overdue > 0:
                    priority = CardPriority.MEDIUM
                else:
                    priority = CardPriority.LOW
                
                cards.append(RecommendationCard(
                    card_id=str(uuid.uuid4()),
                    card_type=CardType.PREVENTIVE_CARE,
                    title=f"📅 {care['name']} is due",
                    description=(
                        f"{care['description']}. {care['coverage']}. "
                        f"{'This is overdue - schedule soon!' if months_overdue > 0 else 'Time for your regular screening.'}"
                    ),
                    priority=priority,
                    icon="🩺",
                    potential_savings=None,  # Preventive care = avoiding future costs
                    actions=[
                        ActionButton(
                            label="Find Provider",
                            action_type="search",
                            action_data={"care_type": care_id}
                        ),
                        ActionButton(
                            label="Schedule Now",
                            action_type="book",
                            action_data={"care_type": care_id}
                        ),
                    ],
                    metadata={
                        "care_type": care_id,
                        "care_name": care["name"],
                        "months_overdue": months_overdue,
                        "coverage": care["coverage"],
                    }
                ))
        
        return cards
    
    def _check_immunizations(self, user: User) -> list[RecommendationCard]:
        """Check if user is due for immunizations."""
        cards = []
        today = date.today()
        current_month = today.month
        
        for vax_id, vax in IMMUNIZATION_SCHEDULE.items():
            # Check age eligibility
            if user.age < vax["min_age"]:
                continue
            
            # Check if seasonal vaccine is in season
            if "season_start_month" in vax:
                start = vax["season_start_month"]
                end = vax["season_end_month"]
                
                # Handle season wrapping around year end
                if start > end:  # e.g., Sept-March
                    in_season = current_month >= start or current_month <= end
                else:
                    in_season = start <= current_month <= end
                
                if not in_season:
                    continue
            
            # Check if user already has this immunization
            has_recent = False
            for imm in user.medical_record.immunizations:
                if vax["name"].lower() in imm.vaccine_name.lower():
                    if vax["frequency_months"] is None:
                        # One-time vaccine already received
                        has_recent = True
                        break
                    else:
                        # Check if within frequency window
                        months_since = (today.year - imm.date_given.year) * 12 + (today.month - imm.date_given.month)
                        if months_since < vax["frequency_months"]:
                            has_recent = True
                            break
            
            if not has_recent:
                cards.append(RecommendationCard(
                    card_id=str(uuid.uuid4()),
                    card_type=CardType.PREVENTIVE_CARE,
                    title=f"💉 Time for your {vax['name']}",
                    description=(
                        f"{vax['description']}. {vax['coverage']}. "
                        f"Protect yourself and those around you."
                    ),
                    priority=CardPriority.MEDIUM,
                    icon="💉",
                    potential_savings=None,
                    actions=[
                        ActionButton(
                            label="Find Pharmacy",
                            action_type="search",
                            action_data={"vaccine": vax_id}
                        ),
                        ActionButton(
                            label="Schedule Appointment",
                            action_type="book",
                            action_data={"vaccine": vax_id}
                        ),
                    ],
                    metadata={
                        "vaccine_id": vax_id,
                        "vaccine_name": vax["name"],
                        "coverage": vax["coverage"],
                    }
                ))
        
        return cards
    
    async def get_context(self, user: User) -> dict[str, Any]:
        """Get preventive care context."""
        return {
            "user_age": user.age,
            "user_gender": user.gender.value,
            "immunizations_count": len(user.medical_record.immunizations),
            "last_physical": (
                user.medical_record.last_physical_date.isoformat()
                if user.medical_record.last_physical_date else None
            ),
        }

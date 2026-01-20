"""Error Detection Scanner - Detect billing errors and overcharges."""

import uuid
from datetime import date, timedelta
from collections import defaultdict
from typing import Any

from ..models import (
    User,
    RecommendationCard,
    CardType,
    CardPriority,
    ActionButton,
    Claim,
    ClaimStatus,
)
from .base import Scanner


# Known billing error patterns
ERROR_PATTERNS = {
    "duplicate_charge": {
        "description": "Same procedure billed twice within short period",
        "threshold_days": 3,
    },
    "unbundling": {
        "description": "Procedures that should be billed together were billed separately",
        "common_pairs": [
            ("99213", "36415"),  # Office visit + blood draw
            ("99214", "36415"),
        ],
    },
    "upcoding": {
        "description": "Charged for more extensive service than provided",
        "suspicious_codes": {
            "99215": "99214",  # Level 5 visit when Level 4 expected
            "99223": "99222",  # Hospital Level 3 when Level 2 expected
        },
    },
}


class ErrorDetectionScanner(Scanner):
    """
    Scans for billing errors and potential overcharges.
    
    This scanner:
    - Detects duplicate charges
    - Identifies out-of-network surprise billing
    - Flags suspicious billing patterns
    - Checks for denied claims that should be appealed
    """
    
    @property
    def name(self) -> str:
        return "Error Detection Scanner"
    
    @property
    def description(self) -> str:
        return "Detect billing errors, duplicates, and overcharges"
    
    async def scan(self, user: User) -> list[RecommendationCard]:
        cards = []
        
        if not user.claims_history:
            return cards
        
        # Check for duplicate charges
        cards.extend(self._check_duplicates(user.claims_history))
        
        # Check for out-of-network surprise billing
        cards.extend(self._check_out_of_network(user))
        
        # Check for denied claims worth appealing
        cards.extend(self._check_denied_claims(user.claims_history))
        
        # Check for overcharges (billed > allowed)
        cards.extend(self._check_overcharges(user.claims_history))
        
        return cards
    
    def _check_duplicates(self, claims: list[Claim]) -> list[RecommendationCard]:
        """Check for duplicate charges."""
        cards = []
        
        # Group claims by procedure code
        by_procedure: dict[str, list[Claim]] = defaultdict(list)
        for claim in claims:
            by_procedure[claim.procedure_code].append(claim)
        
        # Check for duplicates within threshold
        for proc_code, proc_claims in by_procedure.items():
            if len(proc_claims) < 2:
                continue
            
            # Sort by date
            sorted_claims = sorted(proc_claims, key=lambda c: c.date_of_service)
            
            for i in range(len(sorted_claims) - 1):
                claim1 = sorted_claims[i]
                claim2 = sorted_claims[i + 1]
                
                days_apart = (claim2.date_of_service - claim1.date_of_service).days
                
                if days_apart <= ERROR_PATTERNS["duplicate_charge"]["threshold_days"]:
                    # Same provider = likely duplicate
                    if claim1.provider_npi == claim2.provider_npi:
                        cards.append(RecommendationCard(
                            card_id=str(uuid.uuid4()),
                            card_type=CardType.ERROR_DETECTION,
                            title=f"⚠️ Possible duplicate charge: ${claim2.billed_amount:.0f}",
                            description=(
                                f"We found two charges for '{claim1.procedure_description}' "
                                f"from {claim1.provider_name} within {days_apart} days. "
                                f"This may be a billing error worth investigating."
                            ),
                            priority=CardPriority.HIGH,
                            icon="⚠️",
                            potential_savings=claim2.patient_responsibility,
                            actions=[
                                ActionButton(
                                    label="Dispute Charge",
                                    action_type="dispute",
                                    action_data={
                                        "claim_id": claim2.claim_id,
                                        "reason": "duplicate_charge"
                                    }
                                ),
                                ActionButton(
                                    label="View Details",
                                    action_type="view",
                                    action_data={"claim_ids": [claim1.claim_id, claim2.claim_id]}
                                ),
                            ],
                            metadata={
                                "duplicate_claim_ids": [claim1.claim_id, claim2.claim_id],
                                "days_apart": days_apart,
                                "potential_refund": claim2.patient_responsibility,
                            }
                        ))
        
        return cards
    
    def _check_out_of_network(self, user: User) -> list[RecommendationCard]:
        """Check for out-of-network surprise billing."""
        cards = []
        
        for claim in user.claims_history:
            if not claim.is_in_network:
                # Calculate how much more they paid vs in-network
                oon_premium = claim.patient_responsibility - (claim.allowed_amount * 0.2)
                
                if oon_premium > 100:  # Only flag if significant
                    cards.append(RecommendationCard(
                        card_id=str(uuid.uuid4()),
                        card_type=CardType.ERROR_DETECTION,
                        title=f"🏥 Out-of-network charge: ${claim.patient_responsibility:.0f}",
                        description=(
                            f"You were charged out-of-network rates at {claim.provider_name}. "
                            f"Under the No Surprises Act, you may be eligible for a lower rate. "
                            f"We can help you dispute this if it was unexpected."
                        ),
                        priority=CardPriority.HIGH,
                        icon="⚠️",
                        potential_savings=oon_premium,
                        actions=[
                            ActionButton(
                                label="File Dispute",
                                action_type="dispute",
                                action_data={
                                    "claim_id": claim.claim_id,
                                    "reason": "surprise_billing"
                                }
                            ),
                            ActionButton(
                                label="Learn About No Surprises Act",
                                action_type="view",
                                action_data={"topic": "no_surprises_act"}
                            ),
                        ],
                        metadata={
                            "claim_id": claim.claim_id,
                            "provider_name": claim.provider_name,
                            "billed_amount": claim.billed_amount,
                            "patient_responsibility": claim.patient_responsibility,
                        }
                    ))
        
        return cards
    
    def _check_denied_claims(self, claims: list[Claim]) -> list[RecommendationCard]:
        """Check for denied claims that might be worth appealing."""
        cards = []
        
        denied_claims = [c for c in claims if c.status == ClaimStatus.DENIED]
        
        for claim in denied_claims:
            if claim.billed_amount > 200:  # Only suggest appeal for significant amounts
                cards.append(RecommendationCard(
                    card_id=str(uuid.uuid4()),
                    card_type=CardType.ERROR_DETECTION,
                    title=f"📋 Denied claim worth appealing: ${claim.billed_amount:.0f}",
                    description=(
                        f"Your claim for '{claim.procedure_description}' was denied. "
                        f"Many denied claims are overturned on appeal. "
                        f"Would you like help preparing an appeal?"
                    ),
                    priority=CardPriority.MEDIUM,
                    icon="📋",
                    potential_savings=claim.billed_amount,
                    actions=[
                        ActionButton(
                            label="Start Appeal",
                            action_type="appeal",
                            action_data={"claim_id": claim.claim_id}
                        ),
                        ActionButton(
                            label="Why Was It Denied?",
                            action_type="view",
                            action_data={"claim_id": claim.claim_id}
                        ),
                    ],
                    metadata={
                        "claim_id": claim.claim_id,
                        "procedure": claim.procedure_description,
                        "billed_amount": claim.billed_amount,
                    }
                ))
        
        return cards
    
    def _check_overcharges(self, claims: list[Claim]) -> list[RecommendationCard]:
        """Check for significantly overcharged services."""
        cards = []
        
        for claim in claims:
            # If billed is significantly higher than allowed
            if claim.billed_amount > claim.allowed_amount * 2:
                overcharge = claim.billed_amount - claim.allowed_amount
                
                if overcharge > 100:
                    cards.append(RecommendationCard(
                        card_id=str(uuid.uuid4()),
                        card_type=CardType.ERROR_DETECTION,
                        title=f"💸 Potential overcharge: ${overcharge:.0f}",
                        description=(
                            f"{claim.provider_name} billed ${claim.billed_amount:.0f} for "
                            f"'{claim.procedure_description}', but the allowed amount is only "
                            f"${claim.allowed_amount:.0f}. This may indicate an error."
                        ),
                        priority=CardPriority.LOW,
                        icon="💸",
                        potential_savings=None,  # Already handled by insurance
                        actions=[
                            ActionButton(
                                label="View Bill Details",
                                action_type="view",
                                action_data={"claim_id": claim.claim_id}
                            ),
                        ],
                        metadata={
                            "claim_id": claim.claim_id,
                            "billed_amount": claim.billed_amount,
                            "allowed_amount": claim.allowed_amount,
                            "overcharge_amount": overcharge,
                        }
                    ))
        
        return cards
    
    async def get_context(self, user: User) -> dict[str, Any]:
        """Get error detection context."""
        denied_count = sum(
            1 for c in user.claims_history if c.status == ClaimStatus.DENIED
        )
        oon_count = sum(
            1 for c in user.claims_history if not c.is_in_network
        )
        
        return {
            "total_claims": len(user.claims_history),
            "denied_claims": denied_count,
            "out_of_network_claims": oon_count,
        }

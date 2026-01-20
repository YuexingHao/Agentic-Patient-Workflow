"""Price Arbitrage Scanner - Find cheaper alternatives for healthcare services."""

import uuid
from typing import Any

from ..models import (
    User,
    RecommendationCard,
    CardType,
    CardPriority,
    ActionButton,
    Provider,
    Claim,
)
from .base import Scanner


# Simulated price data for common procedures (would come from real data in production)
PROCEDURE_PRICES = {
    "99213": {"name": "Office Visit (Est. Patient)", "low": 75, "avg": 150, "high": 250},
    "99214": {"name": "Office Visit (Extended)", "low": 100, "avg": 200, "high": 350},
    "99395": {"name": "Annual Physical (18-39)", "low": 150, "avg": 300, "high": 500},
    "99396": {"name": "Annual Physical (40-64)", "low": 175, "avg": 350, "high": 550},
    "27447": {"name": "Knee Replacement", "low": 15000, "avg": 35000, "high": 65000},
    "43239": {"name": "Upper GI Endoscopy", "low": 1500, "avg": 3500, "high": 6000},
    "45380": {"name": "Colonoscopy", "low": 1200, "avg": 3000, "high": 5500},
    "70553": {"name": "MRI Brain", "low": 400, "avg": 1500, "high": 3500},
    "71046": {"name": "Chest X-Ray", "low": 50, "avg": 150, "high": 400},
}

# Generic alternatives for common brand medications
GENERIC_ALTERNATIVES = {
    "Lipitor": {"generic": "Atorvastatin", "brand_cost": 400, "generic_cost": 15},
    "Nexium": {"generic": "Esomeprazole", "brand_cost": 250, "generic_cost": 20},
    "Crestor": {"generic": "Rosuvastatin", "brand_cost": 350, "generic_cost": 12},
    "Advair": {"generic": "Fluticasone/Salmeterol", "brand_cost": 450, "generic_cost": 85},
    "Lyrica": {"generic": "Pregabalin", "brand_cost": 500, "generic_cost": 25},
    "Synthroid": {"generic": "Levothyroxine", "brand_cost": 120, "generic_cost": 8},
    "Xarelto": {"generic": "Rivaroxaban", "brand_cost": 550, "generic_cost": 45},
}


class PriceArbitrageScanner(Scanner):
    """
    Scans for price arbitrage opportunities.
    
    This scanner:
    - Compares prices for recent/upcoming procedures
    - Identifies cheaper in-network providers
    - Suggests generic medication alternatives
    """
    
    @property
    def name(self) -> str:
        return "Price Arbitrage Scanner"
    
    @property
    def description(self) -> str:
        return "Find cheaper alternatives for procedures and medications"
    
    async def scan(self, user: User) -> list[RecommendationCard]:
        cards = []
        
        # Check for generic medication alternatives
        cards.extend(await self._check_medication_alternatives(user))
        
        # Check for cheaper provider alternatives for recent procedures
        cards.extend(await self._check_provider_alternatives(user))
        
        return cards
    
    async def _check_medication_alternatives(self, user: User) -> list[RecommendationCard]:
        """Check if user is on brand medications with generic alternatives."""
        cards = []
        
        for medication in user.medical_record.medications:
            # Skip if already on generic
            if medication.is_generic:
                continue
            
            # Check if there's a generic alternative
            med_name = medication.name.split()[0]  # Get base name
            if med_name in GENERIC_ALTERNATIVES:
                alt = GENERIC_ALTERNATIVES[med_name]
                savings = alt["brand_cost"] - alt["generic_cost"]
                
                cards.append(RecommendationCard(
                    card_id=str(uuid.uuid4()),
                    card_type=CardType.PRICE_ARBITRAGE,
                    title=f"💊 Save ${savings}/month on {med_name}",
                    description=(
                        f"You're currently on {medication.name}. The generic version "
                        f"({alt['generic']}) is equally effective and costs only "
                        f"${alt['generic_cost']}/month vs ${alt['brand_cost']}/month."
                    ),
                    priority=CardPriority.MEDIUM if savings < 200 else CardPriority.HIGH,
                    icon="💰",
                    potential_savings=savings * 12,  # Annual savings
                    actions=[
                        ActionButton(
                            label="Ask Doctor to Switch",
                            action_type="message",
                            action_data={
                                "template": f"Request switch from {medication.name} to {alt['generic']}"
                            }
                        ),
                        ActionButton(
                            label="Learn More",
                            action_type="view",
                            action_data={"medication": alt["generic"]}
                        ),
                    ],
                    metadata={
                        "brand_name": med_name,
                        "generic_name": alt["generic"],
                        "monthly_savings": savings,
                    }
                ))
        
        return cards
    
    async def _check_provider_alternatives(self, user: User) -> list[RecommendationCard]:
        """Check for cheaper alternatives for high-cost procedures."""
        cards = []
        
        # Look for expensive recent claims that could have been cheaper
        high_cost_claims = [
            claim for claim in user.claims_history
            if claim.billed_amount > 500 and claim.procedure_code in PROCEDURE_PRICES
        ]
        
        for claim in high_cost_claims[:3]:  # Limit to top 3 opportunities
            proc_info = PROCEDURE_PRICES.get(claim.procedure_code)
            if not proc_info:
                continue
            
            # Check if they paid above average
            if claim.patient_responsibility > proc_info["avg"] * 0.3:  # Paid more than 30% of avg
                potential_savings = claim.patient_responsibility - (proc_info["low"] * 0.2)
                
                if potential_savings > 50:  # Only show if savings > $50
                    cards.append(RecommendationCard(
                        card_id=str(uuid.uuid4()),
                        card_type=CardType.PRICE_ARBITRAGE,
                        title=f"🏥 Cheaper option for {proc_info['name']}",
                        description=(
                            f"You paid ${claim.patient_responsibility:.0f} for this procedure at "
                            f"{claim.provider_name}. We found in-network providers offering the "
                            f"same procedure for as low as ${proc_info['low']:.0f}."
                        ),
                        priority=CardPriority.MEDIUM,
                        icon="💰",
                        potential_savings=potential_savings,
                        actions=[
                            ActionButton(
                                label="View Cheaper Options",
                                action_type="view",
                                action_data={
                                    "procedure_code": claim.procedure_code,
                                    "zip_code": user.zip_code
                                }
                            ),
                        ],
                        metadata={
                            "procedure_code": claim.procedure_code,
                            "procedure_name": proc_info["name"],
                            "paid_amount": claim.patient_responsibility,
                            "low_price": proc_info["low"],
                        }
                    ))
        
        return cards
    
    async def get_context(self, user: User) -> dict[str, Any]:
        """Get nearby provider pricing data."""
        return {
            "procedure_prices": PROCEDURE_PRICES,
            "generic_alternatives": GENERIC_ALTERNATIVES,
        }

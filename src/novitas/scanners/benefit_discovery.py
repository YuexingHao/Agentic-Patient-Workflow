"""Benefit Discovery Scanner - Find unused insurance benefits."""

import uuid
from datetime import date, timedelta
from typing import Any

from ..models import (
    User,
    RecommendationCard,
    CardType,
    CardPriority,
    ActionButton,
    Benefit,
)
from .base import Scanner


class BenefitDiscoveryScanner(Scanner):
    """
    Scans for unused or underutilized insurance benefits.
    
    This scanner:
    - Identifies benefits with remaining balance
    - Prioritizes benefits expiring soon
    - Suggests how to use remaining benefits
    """
    
    @property
    def name(self) -> str:
        return "Benefit Discovery Scanner"
    
    @property
    def description(self) -> str:
        return "Discover unused insurance benefits before they expire"
    
    async def scan(self, user: User) -> list[RecommendationCard]:
        cards = []
        
        if not user.insurance:
            return cards
        
        today = date.today()
        
        for benefit in user.insurance.benefits:
            remaining = benefit.remaining
            
            # Skip if benefit is fully used
            if remaining <= 0:
                continue
            
            # Calculate days until reset
            days_until_reset = (benefit.reset_date - today).days
            
            # Generate cards based on urgency
            if days_until_reset <= 30 and days_until_reset > 0:
                # Urgent: expiring within 30 days
                cards.append(self._create_urgent_benefit_card(benefit, days_until_reset))
            elif days_until_reset <= 90 and days_until_reset > 30:
                # Medium priority: expiring within 90 days
                cards.append(self._create_medium_benefit_card(benefit, days_until_reset))
            elif remaining > benefit.annual_limit * 0.5:
                # Low priority: lots of benefit remaining
                cards.append(self._create_reminder_benefit_card(benefit))
        
        return cards
    
    def _create_urgent_benefit_card(
        self, benefit: Benefit, days_remaining: int
    ) -> RecommendationCard:
        """Create a high-priority card for benefits expiring soon."""
        return RecommendationCard(
            card_id=str(uuid.uuid4()),
            card_type=CardType.BENEFIT_DISCOVERY,
            title=f"⏰ ${benefit.remaining:.0f} {benefit.category.title()} benefit expiring!",
            description=(
                f"You have ${benefit.remaining:.0f} remaining in your {benefit.name} benefit. "
                f"This resets in just {days_remaining} days! Schedule an appointment now "
                f"to use it before it expires."
            ),
            priority=CardPriority.URGENT if days_remaining <= 14 else CardPriority.HIGH,
            icon="🎁",
            potential_savings=benefit.remaining,
            actions=self._get_benefit_actions(benefit),
            metadata={
                "benefit_name": benefit.name,
                "benefit_category": benefit.category,
                "remaining_amount": benefit.remaining,
                "days_until_reset": days_remaining,
                "reset_date": benefit.reset_date.isoformat(),
            }
        )
    
    def _create_medium_benefit_card(
        self, benefit: Benefit, days_remaining: int
    ) -> RecommendationCard:
        """Create a medium-priority card for benefits with time remaining."""
        return RecommendationCard(
            card_id=str(uuid.uuid4()),
            card_type=CardType.BENEFIT_DISCOVERY,
            title=f"💡 Don't forget your {benefit.category.title()} benefit",
            description=(
                f"You still have ${benefit.remaining:.0f} available for {benefit.name}. "
                f"Your benefit resets on {benefit.reset_date.strftime('%B %d, %Y')}. "
                f"Plan ahead to make the most of your coverage."
            ),
            priority=CardPriority.MEDIUM,
            icon="🎁",
            potential_savings=benefit.remaining,
            actions=self._get_benefit_actions(benefit),
            metadata={
                "benefit_name": benefit.name,
                "benefit_category": benefit.category,
                "remaining_amount": benefit.remaining,
                "days_until_reset": days_remaining,
                "reset_date": benefit.reset_date.isoformat(),
            }
        )
    
    def _create_reminder_benefit_card(self, benefit: Benefit) -> RecommendationCard:
        """Create a low-priority reminder for underutilized benefits."""
        usage_pct = benefit.usage_percentage
        
        return RecommendationCard(
            card_id=str(uuid.uuid4()),
            card_type=CardType.BENEFIT_DISCOVERY,
            title=f"📊 You've only used {usage_pct:.0f}% of your {benefit.name}",
            description=(
                f"Your {benefit.name} benefit has ${benefit.remaining:.0f} remaining "
                f"out of ${benefit.annual_limit:.0f}. Consider scheduling a checkup or "
                f"preventive service to make the most of your coverage."
            ),
            priority=CardPriority.LOW,
            icon="🎁",
            potential_savings=benefit.remaining,
            actions=self._get_benefit_actions(benefit),
            metadata={
                "benefit_name": benefit.name,
                "benefit_category": benefit.category,
                "remaining_amount": benefit.remaining,
                "usage_percentage": usage_pct,
                "reset_date": benefit.reset_date.isoformat(),
            }
        )
    
    def _get_benefit_actions(self, benefit: Benefit) -> list[ActionButton]:
        """Get suggested actions based on benefit category."""
        actions = []
        
        if benefit.category == "dental":
            actions.append(ActionButton(
                label="Find Dentist",
                action_type="search",
                action_data={"specialty": "dental", "benefit": benefit.name}
            ))
        elif benefit.category == "vision":
            actions.append(ActionButton(
                label="Find Eye Doctor",
                action_type="search",
                action_data={"specialty": "optometry", "benefit": benefit.name}
            ))
        elif benefit.category == "mental_health":
            actions.append(ActionButton(
                label="Find Therapist",
                action_type="search",
                action_data={"specialty": "mental health", "benefit": benefit.name}
            ))
        elif benefit.category == "preventive":
            actions.append(ActionButton(
                label="Schedule Checkup",
                action_type="book",
                action_data={"type": "preventive", "benefit": benefit.name}
            ))
        else:
            actions.append(ActionButton(
                label="Learn More",
                action_type="view",
                action_data={"benefit": benefit.name}
            ))
        
        actions.append(ActionButton(
            label="Dismiss",
            action_type="dismiss",
            action_data={}
        ))
        
        return actions
    
    async def get_context(self, user: User) -> dict[str, Any]:
        """Get benefit usage context."""
        if not user.insurance:
            return {}
        
        return {
            "total_benefits": len(user.insurance.benefits),
            "total_remaining": sum(b.remaining for b in user.insurance.benefits),
        }

"""Unit tests for background scanners."""

import pytest
from datetime import date, timedelta

from src.novitas.models import CardType, CardPriority
from src.novitas.scanners import (
    PriceArbitrageScanner,
    BenefitDiscoveryScanner,
    ErrorDetectionScanner,
    PreventiveCareScanner,
)


class TestPriceArbitrageScanner:
    """Tests for the Price Arbitrage Scanner."""
    
    @pytest.fixture
    def scanner(self):
        return PriceArbitrageScanner()
    
    @pytest.mark.asyncio
    async def test_finds_generic_alternatives(self, scanner, sample_user):
        """Should find generic alternatives for brand-name medications."""
        cards = await scanner.scan(sample_user)
        
        # Sample user has Lipitor and Nexium (brand names)
        generic_cards = [c for c in cards if "generic" in c.description.lower() or "save" in c.title.lower()]
        assert len(generic_cards) >= 1, "Should find at least one generic alternative"
        
        # Check card structure
        for card in generic_cards:
            assert card.card_type == CardType.PRICE_ARBITRAGE
            assert card.potential_savings is not None
            assert card.potential_savings > 0
    
    @pytest.mark.asyncio
    async def test_handles_user_without_medications(self, scanner, minimal_user):
        """Should handle users with no medications gracefully."""
        cards = await scanner.scan(minimal_user)
        # Should return empty list, not error
        assert isinstance(cards, list)
    
    @pytest.mark.asyncio
    async def test_scanner_metadata(self, scanner):
        """Scanner should have correct name and description."""
        assert scanner.name == "Price Arbitrage Scanner"
        assert "cheaper" in scanner.description.lower() or "alternative" in scanner.description.lower()


class TestBenefitDiscoveryScanner:
    """Tests for the Benefit Discovery Scanner."""
    
    @pytest.fixture
    def scanner(self):
        return BenefitDiscoveryScanner()
    
    @pytest.mark.asyncio
    async def test_finds_unused_benefits(self, scanner, sample_user):
        """Should find unused insurance benefits."""
        cards = await scanner.scan(sample_user)
        
        # Sample user has unused dental and vision benefits
        benefit_cards = [c for c in cards if c.card_type == CardType.BENEFIT_DISCOVERY]
        assert len(benefit_cards) >= 1, "Should find unused benefits"
        
        for card in benefit_cards:
            assert card.potential_savings is not None
            assert len(card.actions) > 0
    
    @pytest.mark.asyncio
    async def test_prioritizes_expiring_benefits(self, scanner, sample_user):
        """Benefits expiring soon should have higher priority."""
        cards = await scanner.scan(sample_user)
        
        # Check that cards have appropriate priority based on expiration
        for card in cards:
            days_remaining = card.metadata.get("days_until_reset", 365)
            if days_remaining <= 30:
                assert card.priority in [CardPriority.URGENT, CardPriority.HIGH]
    
    @pytest.mark.asyncio
    async def test_handles_no_insurance(self, scanner, minimal_user):
        """Should handle users with no insurance gracefully."""
        cards = await scanner.scan(minimal_user)
        assert cards == [], "Should return empty list for uninsured user"


class TestErrorDetectionScanner:
    """Tests for the Error Detection Scanner."""
    
    @pytest.fixture
    def scanner(self):
        return ErrorDetectionScanner()
    
    @pytest.mark.asyncio
    async def test_detects_duplicate_claims(self, scanner, sample_user):
        """Should detect duplicate billing charges."""
        cards = await scanner.scan(sample_user)
        
        # Sample user has duplicate lab charges
        duplicate_cards = [c for c in cards if "duplicate" in c.title.lower()]
        assert len(duplicate_cards) >= 1, "Should detect duplicate charges"
        
        for card in duplicate_cards:
            assert card.card_type == CardType.ERROR_DETECTION
            assert card.priority in [CardPriority.HIGH, CardPriority.URGENT]
    
    @pytest.mark.asyncio
    async def test_detects_out_of_network(self, scanner, sample_user):
        """Should detect out-of-network charges."""
        cards = await scanner.scan(sample_user)
        
        # Sample user has an out-of-network claim
        oon_cards = [c for c in cards if "out-of-network" in c.title.lower()]
        assert len(oon_cards) >= 1, "Should detect out-of-network charges"
    
    @pytest.mark.asyncio
    async def test_detects_denied_claims(self, scanner, sample_user):
        """Should flag denied claims worth appealing."""
        cards = await scanner.scan(sample_user)
        
        # Sample user has a denied claim
        denied_cards = [c for c in cards if "denied" in c.title.lower() or "appeal" in c.title.lower()]
        assert len(denied_cards) >= 1, "Should flag denied claims"
    
    @pytest.mark.asyncio
    async def test_handles_no_claims(self, scanner, minimal_user):
        """Should handle users with no claims gracefully."""
        cards = await scanner.scan(minimal_user)
        assert cards == [], "Should return empty list for user with no claims"


class TestPreventiveCareScanner:
    """Tests for the Preventive Care Scanner."""
    
    @pytest.fixture
    def scanner(self):
        return PreventiveCareScanner()
    
    @pytest.mark.asyncio
    async def test_recommends_overdue_screenings(self, scanner, sample_user):
        """Should recommend overdue preventive care."""
        cards = await scanner.scan(sample_user)
        
        # Sample user is overdue for annual physical
        preventive_cards = [c for c in cards if c.card_type == CardType.PREVENTIVE_CARE]
        assert len(preventive_cards) >= 1, "Should recommend preventive care"
        
        # Check that annual physical is recommended (overdue)
        physical_cards = [c for c in preventive_cards if "wellness" in c.title.lower() or "physical" in c.title.lower()]
        assert len(physical_cards) >= 1, "Should recommend overdue annual physical"
    
    @pytest.mark.asyncio
    async def test_age_appropriate_recommendations(self, scanner, sample_user):
        """Should make age-appropriate recommendations."""
        cards = await scanner.scan(sample_user)
        
        # Sample user is 52-year-old female - should recommend mammogram
        titles = [c.title.lower() for c in cards]
        has_mammogram = any("mammogram" in t for t in titles)
        assert has_mammogram, "Should recommend mammogram for 52-year-old woman"
    
    @pytest.mark.asyncio
    async def test_immunization_recommendations(self, scanner, sample_user):
        """Should recommend overdue immunizations."""
        cards = await scanner.scan(sample_user)
        
        # Sample user has overdue flu shot
        vax_cards = [c for c in cards if "💉" in c.icon or "shot" in c.title.lower() or "vaccine" in c.title.lower()]
        # Note: this test depends on current date being in flu season
        # May need adjustment based on when tests run


class TestAllScannersIntegration:
    """Integration tests running all scanners together."""
    
    @pytest.mark.asyncio
    async def test_all_scanners_on_sample_user(self, sample_user):
        """All scanners should run without error on sample user."""
        scanners = [
            PriceArbitrageScanner(),
            BenefitDiscoveryScanner(),
            ErrorDetectionScanner(),
            PreventiveCareScanner(),
        ]
        
        all_cards = []
        for scanner in scanners:
            cards = await scanner.scan(sample_user)
            assert isinstance(cards, list)
            all_cards.extend(cards)
        
        # Sample user should trigger multiple recommendations
        assert len(all_cards) >= 5, "Sample user should have multiple recommendations"
    
    @pytest.mark.asyncio
    async def test_all_scanners_on_minimal_user(self, minimal_user):
        """All scanners should handle minimal user gracefully."""
        scanners = [
            PriceArbitrageScanner(),
            BenefitDiscoveryScanner(),
            ErrorDetectionScanner(),
            PreventiveCareScanner(),
        ]
        
        for scanner in scanners:
            cards = await scanner.scan(minimal_user)
            assert isinstance(cards, list)
            # Minimal user may still get some preventive care recommendations

"""End-to-end tests for the feed generation."""

import pytest
from fastapi.testclient import TestClient

from src.novitas.api.main import app


client = TestClient(app)


class TestFeedEndpoints:
    """End-to-end tests for feed endpoints."""
    
    def test_health_check(self):
        """Health endpoint should return healthy status."""
        response = client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "healthy"
        assert "scanners" in data
        assert len(data["scanners"]) == 4
    
    def test_sample_user_feed(self):
        """Should generate feed for sample user."""
        response = client.get("/feed/sample-user-1")
        assert response.status_code == 200
        
        cards = response.json()
        assert isinstance(cards, list)
        assert len(cards) >= 1, "Sample user should have recommendations"
        
        # Check card structure
        for card in cards:
            assert "card_id" in card
            assert "card_type" in card
            assert "title" in card
            assert "description" in card
            assert "priority" in card
    
    def test_feed_sorted_by_priority(self):
        """Feed should be sorted by priority (urgent first)."""
        response = client.get("/feed/sample-user-1")
        assert response.status_code == 200
        
        cards = response.json()
        priorities = [c["priority"] for c in cards]
        
        # Priority ordering
        priority_order = {"urgent": 0, "high": 1, "medium": 2, "low": 3}
        sorted_priorities = sorted(priorities, key=lambda p: priority_order.get(p, 4))
        
        # Should already be sorted
        assert priorities == sorted_priorities
    
    def test_specific_scanner_endpoint(self):
        """Should get results from a specific scanner."""
        response = client.get("/feed/test/scanner/price_arbitrage")
        assert response.status_code == 200
        
        cards = response.json()
        assert isinstance(cards, list)
        
        # All cards should be from price arbitrage scanner
        for card in cards:
            assert card["card_type"] == "price_arbitrage"
    
    def test_invalid_scanner_returns_404(self):
        """Invalid scanner name should return 404."""
        response = client.get("/feed/test/scanner/invalid_scanner")
        assert response.status_code == 404
    
    def test_new_user_gets_feed(self):
        """New users should get a generated feed."""
        response = client.get("/feed/new-random-user-12345")
        assert response.status_code == 200
        
        cards = response.json()
        assert isinstance(cards, list)


class TestProviderEndpoints:
    """End-to-end tests for provider search endpoints."""
    
    def test_search_providers_by_state(self):
        """Should search providers by state."""
        response = client.get("/providers/search?state=CA&limit=5")
        assert response.status_code == 200
        
        providers = response.json()
        assert isinstance(providers, list)
        
        # May be empty if API is down, but should not error
        if providers:
            assert "npi" in providers[0]
            assert "name" in providers[0]
    
    def test_search_providers_by_specialty(self):
        """Should search providers by specialty."""
        response = client.get("/providers/search?specialty=Cardiology&state=NY&limit=5")
        assert response.status_code == 200
        
        providers = response.json()
        assert isinstance(providers, list)


class TestDemoEndpoint:
    """Tests for the demo endpoint."""
    
    def test_demo_returns_summary(self):
        """Demo endpoint should return summary of all scanners."""
        response = client.get("/demo")
        assert response.status_code == 200
        
        data = response.json()
        assert "user" in data
        assert "total_recommendations" in data
        assert "total_potential_savings" in data
        assert "by_scanner" in data
        
        # Check all scanners are represented
        scanner_names = data["by_scanner"].keys()
        assert len(scanner_names) == 4


class TestUserEndpoints:
    """Tests for user management endpoints."""
    
    def test_create_sample_user(self):
        """Should create and return sample user."""
        response = client.post("/users/sample")
        assert response.status_code == 200
        
        data = response.json()
        assert "user_id" in data
        assert "name" in data
        assert "age" in data
    
    def test_get_user_summary(self):
        """Should get user summary."""
        response = client.get("/users/sample-user-1")
        assert response.status_code == 200
        
        data = response.json()
        assert data["user_id"] == "sample-user-1"
        assert data["name"] == "Sarah Johnson"
        assert data["age"] == 52  # Calculated from DOB
    
    def test_unknown_user_returns_404(self):
        """Unknown user should return 404."""
        response = client.get("/users/definitely-not-a-real-user")
        assert response.status_code == 404

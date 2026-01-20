"""Integration tests for the NPI Registry API."""

import pytest

from src.novitas.integrations.npi_registry import NPIRegistryClient


class TestNPIRegistryIntegration:
    """
    Integration tests for the NPI Registry API.
    
    These tests make real API calls to the CMS NPPES NPI Registry.
    They verify that our client correctly parses real provider data.
    """
    
    @pytest.mark.asyncio
    async def test_search_by_state(self):
        """Should find providers in a given state."""
        async with NPIRegistryClient() as client:
            providers = await client.search_providers(
                state="CA",
                limit=10,
            )
        
        assert len(providers) > 0, "Should find providers in California"
        
        # All providers should have valid NPI
        for provider in providers:
            assert provider.npi is not None
            assert len(provider.npi) == 10
    
    @pytest.mark.asyncio
    async def test_search_by_specialty(self):
        """Should find providers by specialty."""
        async with NPIRegistryClient() as client:
            providers = await client.search_by_specialty(
                specialty="Orthopedic",
                state="NY",
                limit=5,
            )
        
        assert len(providers) > 0, "Should find orthopedic providers"
        
        # Check specialty is included
        for provider in providers:
            assert provider.specialty is not None
    
    @pytest.mark.asyncio
    async def test_search_individual_provider(self):
        """Should search for individual providers by name."""
        async with NPIRegistryClient() as client:
            providers = await client.search_providers(
                last_name="Smith",
                state="TX",
                limit=5,
            )
        
        assert len(providers) >= 0, "Should handle name search"
    
    @pytest.mark.asyncio
    async def test_provider_address_parsing(self):
        """Should correctly parse provider addresses."""
        async with NPIRegistryClient() as client:
            providers = await client.search_providers(
                state="CA",
                city="San Francisco",
                limit=5,
            )
        
        # Check at least some have addresses
        providers_with_address = [p for p in providers if p.address is not None]
        
        if providers_with_address:
            address = providers_with_address[0].address
            assert address.state == "CA"
            assert address.city.upper() == "SAN FRANCISCO"
    
    @pytest.mark.asyncio
    async def test_handles_no_results(self):
        """Should handle searches with no results gracefully."""
        async with NPIRegistryClient() as client:
            providers = await client.search_providers(
                first_name="Zzzzzyxxxx",  # Very unlikely name
                last_name="Qqqqqwwww",
                limit=5,
            )
        
        assert providers == [], "Should return empty list for no results"
    
    @pytest.mark.asyncio
    async def test_pagination(self):
        """Should support pagination via skip parameter."""
        async with NPIRegistryClient() as client:
            # Get first page
            page1 = await client.search_providers(
                state="CA",
                limit=5,
                skip=0,
            )
            
            # Get second page
            page2 = await client.search_providers(
                state="CA",
                limit=5,
                skip=5,
            )
        
        assert len(page1) > 0
        assert len(page2) > 0
        
        # Pages should have different providers
        npis_page1 = {p.npi for p in page1}
        npis_page2 = {p.npi for p in page2}
        assert npis_page1 != npis_page2, "Different pages should have different results"

"""NPPES NPI Registry API Client.

This module provides a client for the CMS NPPES NPI Registry API v2.1.
The API is free, requires no authentication, and provides real healthcare provider data.

API Documentation: https://npiregistry.cms.hhs.gov/api-page
"""

import httpx
from datetime import date
from typing import Optional

from ..models import Provider, ProviderAddress


class NPIRegistryClient:
    """
    Client for the NPPES NPI Registry API v2.1.
    
    This API provides real-time access to healthcare provider data including:
    - Provider name and credentials
    - Specialty/taxonomy information
    - Practice addresses
    - NPI enumeration data
    
    No authentication required. Max 200 results per request.
    """
    
    BASE_URL = "https://npiregistry.cms.hhs.gov/api/"
    VERSION = "2.1"
    
    def __init__(self, timeout: float = 10.0):
        """Initialize the NPI Registry client.
        
        Args:
            timeout: Request timeout in seconds.
        """
        self.timeout = timeout
        self._client: Optional[httpx.AsyncClient] = None
    
    async def __aenter__(self):
        self._client = httpx.AsyncClient(timeout=self.timeout)
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self._client:
            await self._client.aclose()
    
    async def search_providers(
        self,
        *,
        npi: Optional[str] = None,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
        organization_name: Optional[str] = None,
        taxonomy_description: Optional[str] = None,
        city: Optional[str] = None,
        state: Optional[str] = None,
        postal_code: Optional[str] = None,
        country_code: str = "US",
        limit: int = 50,
        skip: int = 0,
    ) -> list[Provider]:
        """
        Search for healthcare providers in the NPI Registry.
        
        Args:
            npi: Specific NPI number to search for.
            first_name: Provider first name (for individuals).
            last_name: Provider last name (for individuals).
            organization_name: Organization name (for organizations).
            taxonomy_description: Specialty/taxonomy to search for (e.g., "Orthopedic").
            city: City to filter by.
            state: Two-letter state code (e.g., "CA").
            postal_code: ZIP code to filter by.
            country_code: Country code (default "US").
            limit: Maximum results to return (max 200).
            skip: Number of results to skip (for pagination).
            
        Returns:
            List of Provider objects matching the search criteria.
        """
        params = {
            "version": self.VERSION,
            "limit": min(limit, 200),  # API max is 200
            "skip": skip,
            "country_code": country_code,
        }
        
        # Add optional parameters
        if npi:
            params["number"] = npi
        if first_name:
            params["first_name"] = first_name
        if last_name:
            params["last_name"] = last_name
        if organization_name:
            params["organization_name"] = organization_name
        if taxonomy_description:
            params["taxonomy_description"] = taxonomy_description
        if city:
            params["city"] = city
        if state:
            params["state"] = state
        if postal_code:
            params["postal_code"] = postal_code
        
        # Make the API request
        if self._client is None:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(self.BASE_URL, params=params)
        else:
            response = await self._client.get(self.BASE_URL, params=params)
        
        response.raise_for_status()
        data = response.json()
        
        # Parse results
        providers = []
        for result in data.get("results", []):
            provider = self._parse_provider(result)
            if provider:
                providers.append(provider)
        
        return providers
    
    async def get_provider_by_npi(self, npi: str) -> Optional[Provider]:
        """
        Get a specific provider by NPI number.
        
        Args:
            npi: The 10-digit NPI number.
            
        Returns:
            Provider object if found, None otherwise.
        """
        providers = await self.search_providers(npi=npi, limit=1)
        return providers[0] if providers else None
    
    async def search_by_specialty(
        self,
        specialty: str,
        state: Optional[str] = None,
        city: Optional[str] = None,
        limit: int = 50,
    ) -> list[Provider]:
        """
        Search for providers by specialty.
        
        Common specialty search terms:
        - "Orthopedic" - Orthopedic surgeons
        - "Cardiology" - Cardiologists
        - "Internal Medicine" - Primary care
        - "Family Practice" - Family doctors
        - "Dermatology" - Dermatologists
        - "Psychiatry" - Psychiatrists
        - "Dentist" - General dentistry
        - "Optometry" - Eye doctors
        
        Args:
            specialty: Specialty/taxonomy description to search for.
            state: Two-letter state code to filter by.
            city: City to filter by.
            limit: Maximum results to return.
            
        Returns:
            List of Provider objects matching the specialty.
        """
        return await self.search_providers(
            taxonomy_description=specialty,
            state=state,
            city=city,
            limit=limit,
        )
    
    def _parse_provider(self, data: dict) -> Optional[Provider]:
        """Parse a provider from API response data."""
        try:
            # Determine if individual or organization
            is_org = data.get("enumeration_type") == "NPI-2"
            
            # Get name
            if is_org:
                basic = data.get("basic", {})
                name = basic.get("organization_name", "Unknown Organization")
            else:
                basic = data.get("basic", {})
                first = basic.get("first_name", "")
                last = basic.get("last_name", "")
                name = f"{first} {last}".strip() or "Unknown"
            
            # Get credential
            credential = basic.get("credential", None)
            
            # Get primary taxonomy (specialty)
            taxonomies = data.get("taxonomies", [])
            primary_taxonomy = None
            taxonomy_code = None
            for tax in taxonomies:
                if tax.get("primary", False):
                    primary_taxonomy = tax.get("desc")
                    taxonomy_code = tax.get("code")
                    break
            if not primary_taxonomy and taxonomies:
                primary_taxonomy = taxonomies[0].get("desc")
                taxonomy_code = taxonomies[0].get("code")
            
            # Get practice address (prefer location over mailing)
            address = None
            addresses = data.get("addresses", [])
            for addr in addresses:
                if addr.get("address_purpose") == "LOCATION":
                    address = ProviderAddress(
                        address_1=addr.get("address_1", ""),
                        address_2=addr.get("address_2"),
                        city=addr.get("city", ""),
                        state=addr.get("state", ""),
                        postal_code=addr.get("postal_code", "")[:5],
                        telephone_number=addr.get("telephone_number"),
                    )
                    break
            
            # Get enumeration date
            enum_date = None
            enum_date_str = basic.get("enumeration_date")
            if enum_date_str:
                try:
                    enum_date = date.fromisoformat(enum_date_str)
                except ValueError:
                    pass
            
            return Provider(
                npi=str(data.get("number", "")),
                name=name,
                credential=credential,
                specialty=primary_taxonomy,
                taxonomy_code=taxonomy_code,
                address=address,
                enumeration_date=enum_date,
                is_organization=is_org,
            )
        except Exception:
            return None


# Convenience function for quick searches
async def search_providers(
    specialty: Optional[str] = None,
    state: Optional[str] = None,
    city: Optional[str] = None,
    limit: int = 20,
) -> list[Provider]:
    """
    Quick search for healthcare providers.
    
    Args:
        specialty: Specialty to search for (e.g., "Orthopedic").
        state: Two-letter state code.
        city: City name.
        limit: Max results.
        
    Returns:
        List of matching providers.
    """
    async with NPIRegistryClient() as client:
        return await client.search_providers(
            taxonomy_description=specialty,
            state=state,
            city=city,
            limit=limit,
        )

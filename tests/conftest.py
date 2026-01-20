"""Pytest configuration and fixtures."""

import pytest
from datetime import date

from src.novitas.models import (
    User,
    Gender,
    Insurance,
    Benefit,
    Claim,
    ClaimStatus,
    MedicalRecord,
    Condition,
    Medication,
    Allergy,
    Immunization,
    ConditionSeverity,
)
from src.novitas.data.generators import generate_sample_user, generate_user


@pytest.fixture
def sample_user() -> User:
    """Get the sample user designed for testing all scanners."""
    return generate_sample_user()


@pytest.fixture
def random_user() -> User:
    """Get a randomly generated user."""
    return generate_user()


@pytest.fixture
def minimal_user() -> User:
    """Get a minimal user with little data for edge case testing."""
    return User(
        user_id="minimal-user",
        first_name="Test",
        last_name="User",
        date_of_birth=date(1990, 1, 1),
        gender=Gender.MALE,
        zip_code="10001",
        insurance=None,
        medical_record=MedicalRecord(),
        claims_history=[],
    )

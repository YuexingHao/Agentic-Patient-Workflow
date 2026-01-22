"""Beanie document models for MongoDB."""

from datetime import datetime
from typing import Optional
from beanie import Document, Indexed
from pydantic import EmailStr, Field


class User(Document):
    """User account stored in MongoDB."""

    email: Indexed(EmailStr, unique=True)
    hashed_password: str
    first_name: str
    last_name: str
    is_active: bool = True
    is_verified: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Health profile data
    date_of_birth: Optional[str] = None  # YYYY-MM-DD
    gender: Optional[str] = None
    zip_code: Optional[str] = None
    insurance_data: Optional[dict] = None
    medical_record: Optional[dict] = None
    onboarding_completed: bool = False

    class Settings:
        name = "users"


class ChatSession(Document):
    """Chat session/conversation."""

    user_id: Indexed(str)
    title: str = "New Chat"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Settings:
        name = "chat_sessions"


class ChatMessage(Document):
    """Individual chat message."""

    session_id: Indexed(str)
    role: str  # "user" or "assistant"
    content: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Metadata for extracted health info
    extracted_data: Optional[dict] = None

    class Settings:
        name = "chat_messages"

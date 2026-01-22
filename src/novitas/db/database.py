"""MongoDB database configuration using Motor and Beanie."""

import os
from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
DATABASE_NAME = os.getenv("MONGODB_DATABASE", "novitas")

client: AsyncIOMotorClient = None


async def init_db():
    """Initialize MongoDB connection and Beanie ODM."""
    global client
    client = AsyncIOMotorClient(MONGODB_URI)

    from .models import User, ChatSession, ChatMessage

    await init_beanie(
        database=client[DATABASE_NAME],
        document_models=[User, ChatSession, ChatMessage]
    )


async def close_db():
    """Close MongoDB connection."""
    global client
    if client:
        client.close()

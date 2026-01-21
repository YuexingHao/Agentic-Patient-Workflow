"""Comprehensive tests for chat endpoints."""

import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from unittest.mock import patch, MagicMock

from src.novitas.api.main import app
from src.novitas.db.database import Base, get_db


# Test database setup
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"
test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSessionLocal = async_sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def override_get_db():
    """Override database dependency for tests."""
    async with TestSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


@pytest.fixture(autouse=True)
async def setup_test_db():
    """Set up test database before each test."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def client():
    """Create async test client."""
    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest.fixture
async def auth_headers(client: AsyncClient):
    """Create user and return auth headers."""
    user_data = {
        "email": "chat_test@example.com",
        "password": "testpassword123",
        "first_name": "Chat",
        "last_name": "Test"
    }
    await client.post("/auth/register", json=user_data)
    response = await client.post("/auth/login", json={
        "email": user_data["email"],
        "password": user_data["password"]
    })
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


class TestChatEndpoints:
    """Tests for chat endpoints."""
    
    @patch('src.novitas.chat.router.get_llm_client')
    async def test_send_message_creates_session(
        self, mock_llm, client: AsyncClient, auth_headers
    ):
        """Test sending a message creates a new chat session."""
        # Mock LLM response
        mock_client = MagicMock()
        mock_client.chat.return_value = "Hello! I'm Novitas, your health assistant."
        mock_llm.return_value = mock_client
        
        response = await client.post(
            "/chat",
            json={"message": "Hello, I need help with my health"},
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert "session_id" in data
        assert data["message"]["role"] == "user"
        assert data["response"]["role"] == "assistant"
        assert len(data["response"]["content"]) > 0
    
    @patch('src.novitas.chat.router.get_llm_client')
    async def test_continue_conversation(
        self, mock_llm, client: AsyncClient, auth_headers
    ):
        """Test continuing an existing conversation."""
        mock_client = MagicMock()
        mock_client.chat.return_value = "I understand. Tell me more about your symptoms."
        mock_llm.return_value = mock_client
        
        # First message
        response1 = await client.post(
            "/chat",
            json={"message": "I have a headache"},
            headers=auth_headers
        )
        session_id = response1.json()["session_id"]
        
        # Second message in same session
        response2 = await client.post(
            "/chat",
            json={"message": "It started yesterday", "session_id": session_id},
            headers=auth_headers
        )
        assert response2.status_code == 200
        assert response2.json()["session_id"] == session_id
    
    async def test_chat_requires_auth(self, client: AsyncClient):
        """Test chat endpoint requires authentication."""
        response = await client.post(
            "/chat",
            json={"message": "Hello"}
        )
        assert response.status_code == 401
    
    @patch('src.novitas.chat.router.get_llm_client')
    async def test_list_sessions(
        self, mock_llm, client: AsyncClient, auth_headers
    ):
        """Test listing chat sessions."""
        mock_client = MagicMock()
        mock_client.chat.return_value = "Response"
        mock_llm.return_value = mock_client
        
        # Create a session
        await client.post(
            "/chat",
            json={"message": "Test message"},
            headers=auth_headers
        )
        
        # List sessions
        response = await client.get("/chat/sessions", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1
        assert "id" in data[0]
        assert "title" in data[0]
    
    @patch('src.novitas.chat.router.get_llm_client')
    async def test_get_session_history(
        self, mock_llm, client: AsyncClient, auth_headers
    ):
        """Test getting session history with messages."""
        mock_client = MagicMock()
        mock_client.chat.return_value = "Response"
        mock_llm.return_value = mock_client
        
        # Create a session with messages
        response = await client.post(
            "/chat",
            json={"message": "Test"},
            headers=auth_headers
        )
        session_id = response.json()["session_id"]
        
        # Get session history
        response = await client.get(
            f"/chat/sessions/{session_id}",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert "session" in data
        assert "messages" in data
        assert len(data["messages"]) == 2  # User + Assistant
    
    @patch('src.novitas.chat.router.get_llm_client')
    async def test_delete_session(
        self, mock_llm, client: AsyncClient, auth_headers
    ):
        """Test deleting a chat session."""
        mock_client = MagicMock()
        mock_client.chat.return_value = "Response"
        mock_llm.return_value = mock_client
        
        # Create a session
        response = await client.post(
            "/chat",
            json={"message": "Test"},
            headers=auth_headers
        )
        session_id = response.json()["session_id"]
        
        # Delete session
        response = await client.delete(
            f"/chat/sessions/{session_id}",
            headers=auth_headers
        )
        assert response.status_code == 200
        
        # Verify it's deleted
        response = await client.get(
            f"/chat/sessions/{session_id}",
            headers=auth_headers
        )
        assert response.status_code == 404
    
    async def test_access_other_users_session(self, client: AsyncClient):
        """Test users cannot access other users' sessions."""
        # Create first user
        await client.post("/auth/register", json={
            "email": "user1@example.com",
            "password": "password123",
            "first_name": "User",
            "last_name": "One"
        })
        token1_resp = await client.post("/auth/login", json={
            "email": "user1@example.com",
            "password": "password123"
        })
        token1 = token1_resp.json()["access_token"]
        
        # Create second user
        await client.post("/auth/register", json={
            "email": "user2@example.com",
            "password": "password123",
            "first_name": "User",
            "last_name": "Two"
        })
        token2_resp = await client.post("/auth/login", json={
            "email": "user2@example.com",
            "password": "password123"
        })
        token2 = token2_resp.json()["access_token"]
        
        # User1 creates a session
        with patch('src.novitas.chat.router.get_llm_client') as mock_llm:
            mock_client = MagicMock()
            mock_client.chat.return_value = "Response"
            mock_llm.return_value = mock_client
            
            response = await client.post(
                "/chat",
                json={"message": "Secret message"},
                headers={"Authorization": f"Bearer {token1}"}
            )
            session_id = response.json()["session_id"]
        
        # User2 tries to access User1's session
        response = await client.get(
            f"/chat/sessions/{session_id}",
            headers={"Authorization": f"Bearer {token2}"}
        )
        assert response.status_code == 404  # Should not find it

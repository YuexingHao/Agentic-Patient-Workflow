"""Comprehensive tests for authentication endpoints."""

import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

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


class TestHealthCheck:
    """Tests for health check endpoint."""
    
    async def test_health_check(self, client: AsyncClient):
        """Test health check returns healthy status."""
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "timestamp" in data
        assert "scanners" in data


class TestUserRegistration:
    """Tests for user registration endpoint."""
    
    async def test_register_success(self, client: AsyncClient):
        """Test successful user registration."""
        user_data = {
            "email": "test@example.com",
            "password": "securepassword123",
            "first_name": "Test",
            "last_name": "User"
        }
        response = await client.post("/auth/register", json=user_data)
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == user_data["email"]
        assert data["first_name"] == user_data["first_name"]
        assert data["last_name"] == user_data["last_name"]
        assert data["is_active"] is True
        assert "id" in data
        assert "hashed_password" not in data  # Should not expose password
    
    async def test_register_duplicate_email(self, client: AsyncClient):
        """Test registration with duplicate email fails."""
        user_data = {
            "email": "duplicate@example.com",
            "password": "password123",
            "first_name": "Test",
            "last_name": "User"
        }
        # First registration
        await client.post("/auth/register", json=user_data)
        # Second registration with same email
        response = await client.post("/auth/register", json=user_data)
        assert response.status_code == 400
        assert "already registered" in response.json()["detail"].lower()
    
    async def test_register_invalid_email(self, client: AsyncClient):
        """Test registration with invalid email fails."""
        user_data = {
            "email": "not-an-email",
            "password": "password123",
            "first_name": "Test",
            "last_name": "User"
        }
        response = await client.post("/auth/register", json=user_data)
        assert response.status_code == 422  # Validation error
    
    async def test_register_missing_fields(self, client: AsyncClient):
        """Test registration with missing fields fails."""
        response = await client.post("/auth/register", json={"email": "test@example.com"})
        assert response.status_code == 422


class TestUserLogin:
    """Tests for user login endpoints."""
    
    @pytest.fixture
    async def registered_user(self, client: AsyncClient):
        """Create a registered user for login tests."""
        user_data = {
            "email": "login@example.com",
            "password": "testpassword123",
            "first_name": "Login",
            "last_name": "Test"
        }
        await client.post("/auth/register", json=user_data)
        return user_data
    
    async def test_login_success(self, client: AsyncClient, registered_user):
        """Test successful login returns JWT token."""
        login_data = {
            "email": registered_user["email"],
            "password": registered_user["password"]
        }
        response = await client.post("/auth/login", json=login_data)
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert "expires_at" in data
    
    async def test_login_wrong_password(self, client: AsyncClient, registered_user):
        """Test login with wrong password fails."""
        login_data = {
            "email": registered_user["email"],
            "password": "wrongpassword"
        }
        response = await client.post("/auth/login", json=login_data)
        assert response.status_code == 401
    
    async def test_login_nonexistent_user(self, client: AsyncClient):
        """Test login with non-existent user fails."""
        login_data = {
            "email": "nonexistent@example.com",
            "password": "password123"
        }
        response = await client.post("/auth/login", json=login_data)
        assert response.status_code == 401
    
    async def test_oauth2_token_endpoint(self, client: AsyncClient, registered_user):
        """Test OAuth2 compatible token endpoint."""
        response = await client.post(
            "/auth/token",
            data={
                "username": registered_user["email"],
                "password": registered_user["password"]
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data


class TestProtectedEndpoints:
    """Tests for protected endpoints requiring authentication."""
    
    @pytest.fixture
    async def auth_token(self, client: AsyncClient):
        """Get authentication token for tests."""
        user_data = {
            "email": "protected@example.com",
            "password": "testpassword123",
            "first_name": "Protected",
            "last_name": "Test"
        }
        await client.post("/auth/register", json=user_data)
        response = await client.post("/auth/login", json={
            "email": user_data["email"],
            "password": user_data["password"]
        })
        return response.json()["access_token"]
    
    async def test_get_current_user(self, client: AsyncClient, auth_token):
        """Test getting current user info with valid token."""
        response = await client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "protected@example.com"
        assert "first_name" in data
    
    async def test_access_without_token(self, client: AsyncClient):
        """Test accessing protected endpoint without token fails."""
        response = await client.get("/auth/me")
        assert response.status_code == 401
    
    async def test_access_with_invalid_token(self, client: AsyncClient):
        """Test accessing protected endpoint with invalid token fails."""
        response = await client.get(
            "/auth/me",
            headers={"Authorization": "Bearer invalid-token"}
        )
        assert response.status_code == 401

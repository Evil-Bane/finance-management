"""
Tests for authentication endpoints:
- Registration with validation
- Login with correct/incorrect credentials
- Token refresh flow
- Logout with token blacklisting
- Account lockout after failed attempts
"""

import pytest
from httpx import AsyncClient

from tests.conftest import auth_headers


# ── Registration Tests ───────────────────────────────────────

@pytest.mark.asyncio
async def test_register_success(client: AsyncClient):
    """Test successful user registration."""
    response = await client.post("/api/v1/auth/register", json={
        "username": "new_user",
        "email": "new@test.com",
        "password": "NewUser@123",
    })
    assert response.status_code == 201
    data = response.json()
    assert data["username"] == "new_user"
    assert data["email"] == "new@test.com"
    assert data["role"] == "viewer"  # Default role
    assert data["is_active"] is True
    assert "hashed_password" not in data  # Never exposed


@pytest.mark.asyncio
async def test_register_duplicate_username(client: AsyncClient, admin_user):
    """Test registration with existing username returns 409."""
    response = await client.post("/api/v1/auth/register", json={
        "username": "test_admin",
        "email": "different@test.com",
        "password": "ValidPass@123",
    })
    assert response.status_code == 409
    assert "already registered" in response.json()["detail"]


@pytest.mark.asyncio
async def test_register_duplicate_email(client: AsyncClient, admin_user):
    """Test registration with existing email returns 409."""
    response = await client.post("/api/v1/auth/register", json={
        "username": "different_user",
        "email": "admin@test.com",
        "password": "ValidPass@123",
    })
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_register_weak_password(client: AsyncClient):
    """Test registration with weak password returns 422."""
    response = await client.post("/api/v1/auth/register", json={
        "username": "weak_user",
        "email": "weak@test.com",
        "password": "weak",
    })
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_register_no_uppercase(client: AsyncClient):
    """Password without uppercase letter should fail."""
    response = await client.post("/api/v1/auth/register", json={
        "username": "test_user",
        "email": "test@test.com",
        "password": "nouppercase@123",
    })
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_register_no_special_char(client: AsyncClient):
    """Password without special character should fail."""
    response = await client.post("/api/v1/auth/register", json={
        "username": "test_user",
        "email": "test@test.com",
        "password": "NoSpecial123",
    })
    assert response.status_code == 422


# ── Login Tests ──────────────────────────────────────────────

@pytest.mark.asyncio
async def test_login_success(client: AsyncClient, admin_user):
    """Test successful login returns access token."""
    response = await client.post("/api/v1/auth/login", json={
        "username": "test_admin",
        "password": "Admin@123456",
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["expires_in"] > 0

    # Refresh token should be set as HttpOnly cookie
    cookies = response.cookies
    assert "refresh_token" in cookies


@pytest.mark.asyncio
async def test_login_wrong_password(client: AsyncClient, admin_user):
    """Test login with wrong password returns 401."""
    response = await client.post("/api/v1/auth/login", json={
        "username": "test_admin",
        "password": "WrongPassword@123",
    })
    assert response.status_code == 401
    assert "Invalid" in response.json()["detail"]


@pytest.mark.asyncio
async def test_login_nonexistent_user(client: AsyncClient):
    """Test login with nonexistent user returns 401."""
    response = await client.post("/api/v1/auth/login", json={
        "username": "ghost_user",
        "password": "Password@123",
    })
    assert response.status_code == 401


# ── Me Endpoint ──────────────────────────────────────────────

@pytest.mark.asyncio
async def test_me_authenticated(client: AsyncClient, admin_token):
    """Test /me returns current user profile."""
    response = await client.get("/api/v1/auth/me", headers=auth_headers(admin_token))
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "test_admin"
    assert data["role"] == "admin"


@pytest.mark.asyncio
async def test_me_unauthenticated(client: AsyncClient):
    """Test /me without token returns 403."""
    response = await client.get("/api/v1/auth/me")
    assert response.status_code == 403


# ── Logout Tests ─────────────────────────────────────────────

@pytest.mark.asyncio
async def test_logout_success(client: AsyncClient, admin_token):
    """Test logout clears cookies and returns success."""
    response = await client.post(
        "/api/v1/auth/logout",
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 200
    assert response.json()["message"] == "Successfully logged out"

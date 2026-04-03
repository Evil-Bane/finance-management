"""
Tests for user management endpoints (admin-only operations).
"""

import pytest
from httpx import AsyncClient

from tests.conftest import auth_headers


@pytest.mark.asyncio
async def test_list_users_admin(client: AsyncClient, admin_token, analyst_user, viewer_user):
    """Admin can list all users."""
    response = await client.get("/api/v1/users", headers=auth_headers(admin_token))
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 3
    assert len(data["items"]) >= 3


@pytest.mark.asyncio
async def test_list_users_analyst_forbidden(client: AsyncClient, analyst_token):
    """Analyst cannot list users."""
    response = await client.get("/api/v1/users", headers=auth_headers(analyst_token))
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_create_user_admin(client: AsyncClient, admin_token):
    """Admin can create a user with a specific role."""
    response = await client.post("/api/v1/users", headers=auth_headers(admin_token), json={
        "username": "new_analyst",
        "email": "new_analyst@test.com",
        "password": "NewAnalyst@123",
        "role": "analyst",
    })
    assert response.status_code == 201
    data = response.json()
    assert data["username"] == "new_analyst"
    assert data["role"] == "analyst"


@pytest.mark.asyncio
async def test_update_user_role(client: AsyncClient, admin_token, viewer_user):
    """Admin can change a user's role."""
    response = await client.patch(
        f"/api/v1/users/{viewer_user.id}",
        headers=auth_headers(admin_token),
        json={"role": "analyst"},
    )
    assert response.status_code == 200
    assert response.json()["role"] == "analyst"


@pytest.mark.asyncio
async def test_deactivate_user(client: AsyncClient, admin_token, viewer_user):
    """Admin can deactivate a user."""
    response = await client.delete(
        f"/api/v1/users/{viewer_user.id}",
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 200
    assert "deactivated" in response.json()["message"]


@pytest.mark.asyncio
async def test_admin_cannot_deactivate_self(client: AsyncClient, admin_token, admin_user):
    """Admin cannot deactivate their own account."""
    response = await client.delete(
        f"/api/v1/users/{admin_user.id}",
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 400

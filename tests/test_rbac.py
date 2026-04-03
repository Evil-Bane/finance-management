"""
Tests for role-based access control (RBAC).
Ensures each role can only access what they're allowed to.
"""

import pytest
from httpx import AsyncClient

from tests.conftest import auth_headers


SAMPLE_RECORD = {
    "amount": 1000.00,
    "type": "income",
    "category": "bonus",
    "date": "2026-04-01T00:00:00",
}


# ── Viewer Tests ─────────────────────────────────────────────

@pytest.mark.asyncio
async def test_viewer_cannot_create_records(client: AsyncClient, viewer_token):
    """Viewer should NOT be able to create records."""
    response = await client.post(
        "/api/v1/records",
        headers=auth_headers(viewer_token),
        json=SAMPLE_RECORD,
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_viewer_cannot_list_records(client: AsyncClient, viewer_token):
    """Viewer should NOT be able to list records."""
    response = await client.get("/api/v1/records", headers=auth_headers(viewer_token))
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_viewer_cannot_manage_users(client: AsyncClient, viewer_token):
    """Viewer should NOT be able to access user management."""
    response = await client.get("/api/v1/users", headers=auth_headers(viewer_token))
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_viewer_can_access_summary(client: AsyncClient, viewer_token):
    """Viewer CAN access the basic summary."""
    response = await client.get("/api/v1/dashboard/summary", headers=auth_headers(viewer_token))
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_viewer_can_access_recent(client: AsyncClient, viewer_token):
    """Viewer CAN access recent activity."""
    response = await client.get("/api/v1/dashboard/recent", headers=auth_headers(viewer_token))
    assert response.status_code == 200


# ── Analyst Tests ────────────────────────────────────────────

@pytest.mark.asyncio
async def test_analyst_can_list_records(client: AsyncClient, analyst_token, admin_token):
    """Analyst CAN list records."""
    # Create a record as admin first
    await client.post("/api/v1/records", headers=auth_headers(admin_token), json=SAMPLE_RECORD)

    response = await client.get("/api/v1/records", headers=auth_headers(analyst_token))
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_analyst_cannot_create_records(client: AsyncClient, analyst_token):
    """Analyst should NOT be able to create records."""
    response = await client.post(
        "/api/v1/records",
        headers=auth_headers(analyst_token),
        json=SAMPLE_RECORD,
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_analyst_cannot_delete_records(client: AsyncClient, analyst_token, admin_token):
    """Analyst should NOT be able to delete records."""
    create_resp = await client.post(
        "/api/v1/records", headers=auth_headers(admin_token), json=SAMPLE_RECORD,
    )
    record_id = create_resp.json()["id"]

    response = await client.delete(
        f"/api/v1/records/{record_id}",
        headers=auth_headers(analyst_token),
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_analyst_can_access_dashboard(client: AsyncClient, analyst_token):
    """Analyst CAN access full dashboard analytics."""
    response = await client.get("/api/v1/dashboard/overview", headers=auth_headers(analyst_token))
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_analyst_cannot_manage_users(client: AsyncClient, analyst_token):
    """Analyst should NOT be able to manage users."""
    response = await client.get("/api/v1/users", headers=auth_headers(analyst_token))
    assert response.status_code == 403


# ── Admin Tests ──────────────────────────────────────────────

@pytest.mark.asyncio
async def test_admin_full_access_records(client: AsyncClient, admin_token):
    """Admin CAN create, read, update, and delete records."""
    # Create
    create_resp = await client.post(
        "/api/v1/records", headers=auth_headers(admin_token), json=SAMPLE_RECORD,
    )
    assert create_resp.status_code == 201
    record_id = create_resp.json()["id"]

    # Read
    get_resp = await client.get(
        f"/api/v1/records/{record_id}", headers=auth_headers(admin_token),
    )
    assert get_resp.status_code == 200

    # Update
    patch_resp = await client.patch(
        f"/api/v1/records/{record_id}",
        headers=auth_headers(admin_token),
        json={"amount": 2000.00},
    )
    assert patch_resp.status_code == 200

    # Delete
    del_resp = await client.delete(
        f"/api/v1/records/{record_id}", headers=auth_headers(admin_token),
    )
    assert del_resp.status_code == 200


# ── Unauthenticated Tests ───────────────────────────────────

@pytest.mark.asyncio
async def test_unauthenticated_access_denied(client: AsyncClient):
    """Unauthenticated requests should be rejected."""
    endpoints = [
        ("GET", "/api/v1/records"),
        ("POST", "/api/v1/records"),
        ("GET", "/api/v1/users"),
        ("GET", "/api/v1/dashboard/overview"),
    ]
    for method, path in endpoints:
        response = await client.request(method, path)
        assert response.status_code == 403, f"{method} {path} should require auth"

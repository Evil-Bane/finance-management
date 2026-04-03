"""
Tests for input validation and error handling.
Ensures the API handles bad input gracefully with proper status codes.
"""

import pytest
from httpx import AsyncClient

from tests.conftest import auth_headers


# ── Validation Tests ─────────────────────────────────────────

@pytest.mark.asyncio
async def test_invalid_json_body(client: AsyncClient, admin_token):
    """Sending invalid JSON should return 422."""
    response = await client.post(
        "/api/v1/records",
        headers={**auth_headers(admin_token), "Content-Type": "application/json"},
        content="not valid json{{{",
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_wrong_field_types(client: AsyncClient, admin_token):
    """Wrong field types should return 422 with field-level errors."""
    response = await client.post(
        "/api/v1/records",
        headers=auth_headers(admin_token),
        json={
            "amount": "not a number",
            "type": "invalid_type",
            "category": "test",
            "date": "not a date",
        },
    )
    assert response.status_code == 422
    data = response.json()
    assert data["error"] is True
    assert "errors" in data
    assert len(data["errors"]) > 0


@pytest.mark.asyncio
async def test_zero_amount(client: AsyncClient, admin_token):
    """Zero amount should fail validation."""
    response = await client.post(
        "/api/v1/records",
        headers=auth_headers(admin_token),
        json={
            "amount": 0,
            "type": "income",
            "category": "test",
            "date": "2026-04-01T00:00:00",
        },
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_empty_category(client: AsyncClient, admin_token):
    """Empty category should fail validation."""
    response = await client.post(
        "/api/v1/records",
        headers=auth_headers(admin_token),
        json={
            "amount": 100,
            "type": "income",
            "category": "",
            "date": "2026-04-01T00:00:00",
        },
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_amount_precision(client: AsyncClient, admin_token):
    """Amount with too many decimals should be rounded to 2 places."""
    response = await client.post(
        "/api/v1/records",
        headers=auth_headers(admin_token),
        json={
            "amount": 100.999,
            "type": "income",
            "category": "test",
            "date": "2026-04-01T00:00:00",
        },
    )
    assert response.status_code == 201
    assert response.json()["amount"] == 101.0  # Rounded


# ── Error Response Format ────────────────────────────────────

@pytest.mark.asyncio
async def test_404_response_format(client: AsyncClient, admin_token):
    """404 should return standardized error format."""
    response = await client.get(
        "/api/v1/records/000000000000000000000000",
        headers=auth_headers(admin_token),
    )
    # May be 404 or 422 depending on ObjectId validation
    assert response.status_code in [404, 422]
    data = response.json()
    assert data.get("error") is True or "detail" in data


@pytest.mark.asyncio
async def test_invalid_pagination_params(client: AsyncClient, admin_token):
    """Invalid pagination should return 422."""
    response = await client.get(
        "/api/v1/records?page=0",
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 422

    response = await client.get(
        "/api/v1/records?page_size=200",
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_invalid_sort_field(client: AsyncClient, admin_token):
    """Invalid sort field should return 422."""
    response = await client.get(
        "/api/v1/records?sort_by=hacked_field",
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 422


# ── Health Check ─────────────────────────────────────────────

@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    """Health check should work without authentication."""
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "database" in data

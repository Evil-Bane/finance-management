"""
Tests for financial records CRUD with filtering, search, and soft-delete.
"""

import pytest
from httpx import AsyncClient

from tests.conftest import auth_headers


SAMPLE_RECORD = {
    "amount": 5000.00,
    "type": "income",
    "category": "salary",
    "date": "2026-04-01T00:00:00",
    "notes": "Monthly salary for April",
}


# ── Create ───────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_create_record_admin(client: AsyncClient, admin_token):
    """Admin can create a financial record."""
    response = await client.post(
        "/api/v1/records",
        headers=auth_headers(admin_token),
        json=SAMPLE_RECORD,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["amount"] == 5000.00
    assert data["type"] == "income"
    assert data["category"] == "salary"


@pytest.mark.asyncio
async def test_create_record_invalid_amount(client: AsyncClient, admin_token):
    """Negative amount should fail validation."""
    response = await client.post(
        "/api/v1/records",
        headers=auth_headers(admin_token),
        json={**SAMPLE_RECORD, "amount": -100},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_record_missing_fields(client: AsyncClient, admin_token):
    """Missing required fields should fail."""
    response = await client.post(
        "/api/v1/records",
        headers=auth_headers(admin_token),
        json={"amount": 100},
    )
    assert response.status_code == 422


# ── Read ─────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_list_records(client: AsyncClient, admin_token):
    """Admin can list records."""
    # Create a record first
    await client.post("/api/v1/records", headers=auth_headers(admin_token), json=SAMPLE_RECORD)

    response = await client.get("/api/v1/records", headers=auth_headers(admin_token))
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    assert len(data["items"]) >= 1


@pytest.mark.asyncio
async def test_list_records_with_filter(client: AsyncClient, admin_token):
    """Filter records by type."""
    await client.post("/api/v1/records", headers=auth_headers(admin_token), json=SAMPLE_RECORD)
    await client.post("/api/v1/records", headers=auth_headers(admin_token), json={
        **SAMPLE_RECORD, "type": "expense", "category": "rent", "amount": 1500,
    })

    response = await client.get(
        "/api/v1/records?type=income",
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 200
    for item in response.json()["items"]:
        assert item["type"] == "income"


@pytest.mark.asyncio
async def test_list_records_pagination(client: AsyncClient, admin_token):
    """Test pagination works correctly."""
    # Create 5 records
    for i in range(5):
        await client.post("/api/v1/records", headers=auth_headers(admin_token), json={
            **SAMPLE_RECORD, "amount": 100 + i,
        })

    response = await client.get(
        "/api/v1/records?page=1&page_size=2",
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 2
    assert data["total"] == 5
    assert data["total_pages"] == 3


@pytest.mark.asyncio
async def test_search_records(client: AsyncClient, admin_token):
    """Search records by category/notes."""
    await client.post("/api/v1/records", headers=auth_headers(admin_token), json=SAMPLE_RECORD)

    response = await client.get(
        "/api/v1/records?search=salary",
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 200
    assert response.json()["total"] >= 1


# ── Update ───────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_update_record(client: AsyncClient, admin_token):
    """Admin can partially update a record."""
    create_resp = await client.post(
        "/api/v1/records", headers=auth_headers(admin_token), json=SAMPLE_RECORD,
    )
    record_id = create_resp.json()["id"]

    response = await client.patch(
        f"/api/v1/records/{record_id}",
        headers=auth_headers(admin_token),
        json={"amount": 6000.00, "notes": "Updated salary"},
    )
    assert response.status_code == 200
    assert response.json()["amount"] == 6000.00
    assert response.json()["notes"] == "Updated salary"


# ── Soft Delete ──────────────────────────────────────────────

@pytest.mark.asyncio
async def test_soft_delete_record(client: AsyncClient, admin_token):
    """Deleted record should not appear in listing."""
    create_resp = await client.post(
        "/api/v1/records", headers=auth_headers(admin_token), json=SAMPLE_RECORD,
    )
    record_id = create_resp.json()["id"]

    # Delete
    del_resp = await client.delete(
        f"/api/v1/records/{record_id}",
        headers=auth_headers(admin_token),
    )
    assert del_resp.status_code == 200

    # Verify it's hidden from listing
    list_resp = await client.get("/api/v1/records", headers=auth_headers(admin_token))
    record_ids = [r["id"] for r in list_resp.json()["items"]]
    assert record_id not in record_ids

    # Verify GET by ID also returns 404
    get_resp = await client.get(
        f"/api/v1/records/{record_id}",
        headers=auth_headers(admin_token),
    )
    assert get_resp.status_code == 404

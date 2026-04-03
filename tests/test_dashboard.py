"""
Tests for dashboard analytics endpoints.
"""

import pytest
from httpx import AsyncClient

from tests.conftest import auth_headers


INCOME_RECORD = {
    "amount": 5000.00,
    "type": "income",
    "category": "salary",
    "date": "2026-04-01T00:00:00",
    "notes": "Monthly salary",
}

EXPENSE_RECORD = {
    "amount": 1500.00,
    "type": "expense",
    "category": "rent",
    "date": "2026-04-01T00:00:00",
    "notes": "Monthly rent",
}


async def seed_test_records(client: AsyncClient, admin_token: str):
    """Helper to create sample records for dashboard tests."""
    await client.post("/api/v1/records", headers=auth_headers(admin_token), json=INCOME_RECORD)
    await client.post("/api/v1/records", headers=auth_headers(admin_token), json=EXPENSE_RECORD)
    await client.post("/api/v1/records", headers=auth_headers(admin_token), json={
        "amount": 200.00, "type": "expense", "category": "food",
        "date": "2026-04-02T00:00:00",
    })


@pytest.mark.asyncio
async def test_balance_summary(client: AsyncClient, admin_token):
    """Test that balance summary correctly calculates totals."""
    await seed_test_records(client, admin_token)

    response = await client.get(
        "/api/v1/dashboard/summary",
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total_income"] == 5000.00
    assert data["total_expenses"] == 1700.00
    assert data["net_balance"] == 3300.00
    assert data["total_records"] == 3


@pytest.mark.asyncio
async def test_category_totals(client: AsyncClient, admin_token):
    """Test category-wise breakdown."""
    await seed_test_records(client, admin_token)

    response = await client.get(
        "/api/v1/dashboard/categories",
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 2  # At least salary, rent, food
    categories = {item["category"] for item in data}
    assert "salary" in categories
    assert "rent" in categories


@pytest.mark.asyncio
async def test_monthly_trends(client: AsyncClient, admin_token):
    """Test monthly trend data shape."""
    await seed_test_records(client, admin_token)

    response = await client.get(
        "/api/v1/dashboard/trends/monthly",
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    point = data[0]
    assert "period" in point
    assert "income" in point
    assert "expense" in point
    assert "net" in point


@pytest.mark.asyncio
async def test_recent_activity(client: AsyncClient, admin_token):
    """Test recent activity returns latest records."""
    await seed_test_records(client, admin_token)

    response = await client.get(
        "/api/v1/dashboard/recent?limit=5",
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) <= 5
    assert len(data) >= 1


@pytest.mark.asyncio
async def test_dashboard_overview(client: AsyncClient, admin_token):
    """Test combined dashboard overview."""
    await seed_test_records(client, admin_token)

    response = await client.get(
        "/api/v1/dashboard/overview",
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 200
    data = response.json()
    assert "balance" in data
    assert "category_totals" in data
    assert "monthly_trends" in data
    assert "recent_activity" in data


@pytest.mark.asyncio
async def test_dashboard_viewer_limited(client: AsyncClient, viewer_token):
    """Viewer can access summary but not categories."""
    response = await client.get(
        "/api/v1/dashboard/summary",
        headers=auth_headers(viewer_token),
    )
    assert response.status_code == 200  # Summary is open to all authenticated

    response = await client.get(
        "/api/v1/dashboard/categories",
        headers=auth_headers(viewer_token),
    )
    assert response.status_code == 403  # Categories need Analyst+

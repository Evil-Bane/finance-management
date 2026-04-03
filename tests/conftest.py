"""
Test fixtures and configuration.
Uses a separate test database cleaned up after each test.

Key design: each test function gets its own Motor client to avoid
event loop conflicts with pytest-asyncio's per-function loop scope.
"""

from typing import AsyncGenerator, Dict

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from beanie import init_beanie
from motor.motor_asyncio import AsyncIOMotorClient

from app.config import settings
from app.main import app
from app.models.user import User, Role
from app.models.record import FinancialRecord
from app.models.audit_log import AuditLog
from app.models.token_blacklist import BlacklistedToken
from app.utils.security import hash_password


# ── Test Database ────────────────────────────────────────────

TEST_DB_NAME = "finance_db_test"


@pytest_asyncio.fixture
async def test_db():
    """
    Initialize a fresh Beanie connection per test.
    Each test gets its own Motor client on the current event loop.
    """
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    db = client[TEST_DB_NAME]

    await init_beanie(
        database=db,
        document_models=[User, FinancialRecord, AuditLog, BlacklistedToken],
    )

    yield db

    # Cleanup: drop all documents from all collections
    for coll_name in await db.list_collection_names():
        await db[coll_name].delete_many({})
    client.close()


# ── Test Client ──────────────────────────────────────────────

@pytest_asyncio.fixture
async def client(test_db) -> AsyncGenerator[AsyncClient, None]:
    """Async HTTP client for testing FastAPI endpoints."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


# ── Sample Users ─────────────────────────────────────────────

@pytest_asyncio.fixture
async def admin_user(test_db) -> User:
    """Create a sample admin user."""
    user = User(
        username="test_admin",
        email="admin@test.com",
        hashed_password=hash_password("Admin@123456"),
        role=Role.ADMIN,
    )
    await user.insert()
    return user


@pytest_asyncio.fixture
async def analyst_user(test_db) -> User:
    """Create a sample analyst user."""
    user = User(
        username="test_analyst",
        email="analyst@test.com",
        hashed_password=hash_password("Analyst@123456"),
        role=Role.ANALYST,
    )
    await user.insert()
    return user


@pytest_asyncio.fixture
async def viewer_user(test_db) -> User:
    """Create a sample viewer user."""
    user = User(
        username="test_viewer",
        email="viewer@test.com",
        hashed_password=hash_password("Viewer@123456"),
        role=Role.VIEWER,
    )
    await user.insert()
    return user


# ── Auth Tokens ──────────────────────────────────────────────

async def get_auth_token(client: AsyncClient, username: str, password: str) -> str:
    """Helper to login and get an access token."""
    response = await client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert response.status_code == 200, f"Login failed for {username}: {response.text}"
    return response.json()["access_token"]


@pytest_asyncio.fixture
async def admin_token(client: AsyncClient, admin_user: User) -> str:
    """Get an access token for the admin user."""
    return await get_auth_token(client, "test_admin", "Admin@123456")


@pytest_asyncio.fixture
async def analyst_token(client: AsyncClient, analyst_user: User) -> str:
    """Get an access token for the analyst user."""
    return await get_auth_token(client, "test_analyst", "Analyst@123456")


@pytest_asyncio.fixture
async def viewer_token(client: AsyncClient, viewer_user: User) -> str:
    """Get an access token for the viewer user."""
    return await get_auth_token(client, "test_viewer", "Viewer@123456")


def auth_headers(token: str) -> Dict[str, str]:
    """Create Authorization headers from a token."""
    return {"Authorization": f"Bearer {token}"}

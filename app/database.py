"""
MongoDB connection and Beanie ODM initialization.
"""

from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie

from app.config import settings


# Global client reference for health checks
_client: AsyncIOMotorClient | None = None


async def init_db() -> None:
    """Initialize MongoDB connection and Beanie ODM."""
    global _client
    _client = AsyncIOMotorClient(settings.MONGODB_URL)
    database = _client[settings.DATABASE_NAME]

    # Import all document models
    from app.models.user import User
    from app.models.record import FinancialRecord
    from app.models.audit_log import AuditLog
    from app.models.token_blacklist import BlacklistedToken

    await init_beanie(
        database=database,
        document_models=[User, FinancialRecord, AuditLog, BlacklistedToken],
    )


async def close_db() -> None:
    """Close MongoDB connection."""
    global _client
    if _client:
        _client.close()
        _client = None


async def check_db_health() -> bool:
    """Check if MongoDB is reachable."""
    try:
        if _client:
            await _client.admin.command("ping")
            return True
        return False
    except Exception:
        return False

"""
Token blacklist model for JWT refresh token invalidation on logout.
Uses MongoDB TTL index for automatic cleanup of expired entries.
"""

from datetime import datetime

from beanie import Document, PydanticObjectId
from pydantic import Field
from pymongo import IndexModel


class BlacklistedToken(Document):
    """
    Stores blacklisted refresh tokens.

    When a user logs out, their refresh token's JTI (JWT ID) is stored here.
    Any subsequent requests using that refresh token will be rejected.

    The TTL index on 'expires_at' ensures MongoDB automatically removes
    entries after the token's original expiration — zero maintenance cleanup.
    """

    token_jti: str  # JWT ID — unique identifier for the token
    user_id: PydanticObjectId
    expires_at: datetime  # Original expiry of the refresh token
    blacklisted_at: datetime = Field(default_factory=datetime.utcnow)

    class Settings:
        name = "token_blacklist"
        indexes = [
            IndexModel([("token_jti", 1)], unique=True),
            # TTL index: MongoDB auto-deletes documents when expires_at is reached
            IndexModel([("expires_at", 1)], expireAfterSeconds=0),
        ]

"""
User document model with role-based access control and account lockout support.
"""

from datetime import datetime
from enum import Enum
from typing import Optional

from beanie import Document
from pydantic import EmailStr, Field
from pymongo import IndexModel


class Role(str, Enum):
    """User roles for RBAC."""
    ADMIN = "admin"
    ANALYST = "analyst"
    VIEWER = "viewer"


class User(Document):
    """
    User document stored in MongoDB.

    Fields:
        username: Unique username for login.
        email: Unique email address.
        hashed_password: Argon2-hashed password (never exposed via API).
        role: One of admin, analyst, viewer.
        is_active: Whether the user can access the system.
        failed_login_attempts: Tracks consecutive failed logins.
        locked_until: Timestamp until which the account is locked.
        created_at / updated_at: Audit timestamps.
    """

    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    hashed_password: str
    role: Role = Role.VIEWER
    is_active: bool = True
    failed_login_attempts: int = 0
    locked_until: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Settings:
        name = "users"
        indexes = [
            IndexModel([("username", 1)], unique=True),
            IndexModel([("email", 1)], unique=True),
            IndexModel([("role", 1)]),
            IndexModel([("is_active", 1)]),
        ]

    class Config:
        json_schema_extra = {
            "example": {
                "username": "john_doe",
                "email": "john@example.com",
                "role": "viewer",
                "is_active": True,
            }
        }

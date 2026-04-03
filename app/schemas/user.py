"""
User request/response schemas — never expose password hashes.
"""

from datetime import datetime
from typing import Optional

from beanie import PydanticObjectId
from pydantic import BaseModel, EmailStr, Field

from app.models.user import Role


# ── Responses ────────────────────────────────────────────────

class UserResponse(BaseModel):
    """User data returned by API — password is NEVER included."""
    id: PydanticObjectId
    username: str
    email: EmailStr
    role: Role
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": "60d5ec49f1a2c8b1f8e4e1a0",
                "username": "john_doe",
                "email": "john@example.com",
                "role": "viewer",
                "is_active": True,
                "created_at": "2026-04-01T00:00:00",
                "updated_at": "2026-04-01T00:00:00",
            }
        }


# ── Admin Requests ───────────────────────────────────────────

class AdminUserCreate(BaseModel):
    """Admin-only: create a user with a specific role."""
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    role: Role = Role.VIEWER

    class Config:
        json_schema_extra = {
            "example": {
                "username": "analyst_user",
                "email": "analyst@example.com",
                "password": "AnalystPass123!",
                "role": "analyst",
            }
        }


class AdminUserUpdate(BaseModel):
    """Admin-only: update user role or status."""
    role: Optional[Role] = None
    is_active: Optional[bool] = None

    class Config:
        json_schema_extra = {
            "example": {
                "role": "analyst",
                "is_active": True,
            }
        }

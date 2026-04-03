"""
Financial record request/response schemas with filtering support.
"""

from datetime import datetime
from typing import Optional

from beanie import PydanticObjectId
from pydantic import BaseModel, Field, field_validator

from app.models.record import RecordType
from app.utils.sanitization import sanitize_string


# ── Requests ─────────────────────────────────────────────────

class RecordCreate(BaseModel):
    """Create a new financial record."""
    amount: float = Field(..., gt=0, description="Amount must be positive")
    type: RecordType
    category: str = Field(..., min_length=1, max_length=100)
    date: datetime
    notes: Optional[str] = Field(None, max_length=500)

    @field_validator("category")
    @classmethod
    def sanitize_category(cls, v: str) -> str:
        return sanitize_string(v)

    @field_validator("notes")
    @classmethod
    def sanitize_notes(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            return sanitize_string(v)
        return v

    @field_validator("amount")
    @classmethod
    def validate_amount_precision(cls, v: float) -> float:
        """Restrict to 2 decimal places for currency."""
        return round(v, 2)

    class Config:
        json_schema_extra = {
            "example": {
                "amount": 5000.00,
                "type": "income",
                "category": "salary",
                "date": "2026-04-01T00:00:00",
                "notes": "Monthly salary for April",
            }
        }


class RecordUpdate(BaseModel):
    """Partial update for a financial record — all fields optional."""
    amount: Optional[float] = Field(None, gt=0)
    type: Optional[RecordType] = None
    category: Optional[str] = Field(None, min_length=1, max_length=100)
    date: Optional[datetime] = None
    notes: Optional[str] = Field(None, max_length=500)

    @field_validator("category")
    @classmethod
    def sanitize_category(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            return sanitize_string(v)
        return v

    @field_validator("notes")
    @classmethod
    def sanitize_notes(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            return sanitize_string(v)
        return v

    @field_validator("amount")
    @classmethod
    def validate_amount_precision(cls, v: Optional[float]) -> Optional[float]:
        if v is not None:
            return round(v, 2)
        return v


# ── Responses ────────────────────────────────────────────────

class RecordResponse(BaseModel):
    """Financial record returned by API."""
    id: PydanticObjectId
    amount: float
    type: RecordType
    category: str
    date: datetime
    notes: Optional[str] = None
    creator_id: PydanticObjectId
    created_at: datetime
    updated_at: datetime
    updated_by: Optional[PydanticObjectId] = None

    class Config:
        from_attributes = True


# ── Filters ──────────────────────────────────────────────────

class RecordFilters(BaseModel):
    """Query parameters for filtering financial records."""
    type: Optional[RecordType] = None
    category: Optional[str] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    search: Optional[str] = Field(None, max_length=100, description="Search in category and notes")
    sort_by: str = Field("date", pattern="^(date|amount|category|created_at)$")
    sort_order: str = Field("desc", pattern="^(asc|desc)$")

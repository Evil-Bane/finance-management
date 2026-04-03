"""
Financial record document model with soft-delete and audit trail support.
"""

from datetime import datetime
from enum import Enum
from typing import Optional

from beanie import Document, PydanticObjectId
from pydantic import Field
from pymongo import IndexModel


class RecordType(str, Enum):
    """Type of financial transaction."""
    INCOME = "income"
    EXPENSE = "expense"


class FinancialRecord(Document):
    """
    Financial record document stored in MongoDB.

    Fields:
        amount: Transaction amount (must be > 0).
        type: Income or expense.
        category: Category label (e.g., "salary", "rent", "food").
        date: Date of the transaction.
        notes: Optional description or notes.
        creator_id: Reference to the User who created this record.
        is_deleted: Soft-delete flag — never truly removed.
        created_at / updated_at / updated_by: Audit trail.
    """

    amount: float = Field(..., gt=0, description="Transaction amount, must be positive")
    type: RecordType
    category: str = Field(..., min_length=1, max_length=100)
    date: datetime
    notes: Optional[str] = Field(None, max_length=500)
    creator_id: PydanticObjectId
    is_deleted: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    updated_by: Optional[PydanticObjectId] = None

    class Settings:
        name = "financial_records"
        indexes = [
            IndexModel([("creator_id", 1)]),
            IndexModel([("category", 1)]),
            IndexModel([("date", -1)]),
            IndexModel([("type", 1)]),
            IndexModel([("is_deleted", 1)]),
            # Compound index for common query: active records by date
            IndexModel([("is_deleted", 1), ("date", -1)]),
        ]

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

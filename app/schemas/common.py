"""
Common schemas: pagination, error responses, success responses.
"""

from typing import Generic, List, Optional, TypeVar

from pydantic import BaseModel, Field


T = TypeVar("T")


# ── Pagination ───────────────────────────────────────────────

class PaginationParams(BaseModel):
    """Query parameters for paginated endpoints."""
    page: int = Field(1, ge=1, description="Page number (1-indexed)")
    page_size: int = Field(20, ge=1, le=100, description="Items per page (max 100)")

    @property
    def skip(self) -> int:
        return (self.page - 1) * self.page_size


class PaginatedResponse(BaseModel, Generic[T]):
    """Generic paginated response wrapper."""
    items: List[T]
    total: int
    page: int
    page_size: int
    total_pages: int

    @classmethod
    def create(cls, items: List[T], total: int, page: int, page_size: int):
        total_pages = max(1, (total + page_size - 1) // page_size)
        return cls(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )


# ── Error / Success Responses ────────────────────────────────

class ErrorResponse(BaseModel):
    """Standardized error response format."""
    error: bool = True
    detail: str
    status_code: int
    request_id: Optional[str] = None

    class Config:
        json_schema_extra = {
            "example": {
                "error": True,
                "detail": "Record not found",
                "status_code": 404,
                "request_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
            }
        }


class SuccessResponse(BaseModel):
    """Standardized success response format."""
    message: str
    data: Optional[dict] = None

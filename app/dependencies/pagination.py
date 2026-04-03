"""
Pagination dependency for FastAPI.
"""

from fastapi import Query

from app.schemas.common import PaginationParams


async def get_pagination(
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page (max 100)"),
) -> PaginationParams:
    """Inject validated pagination parameters into endpoint handlers."""
    return PaginationParams(page=page, page_size=page_size)

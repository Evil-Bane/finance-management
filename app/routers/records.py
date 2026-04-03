"""
Financial records endpoints — CRUD with RBAC, filtering, search, and soft-delete.
"""

from typing import Optional

from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, Query, Request, status

from app.dependencies.auth import get_current_user, role_required
from app.dependencies.pagination import get_pagination
from app.models.record import RecordType
from app.models.user import Role, User
from app.schemas.common import PaginatedResponse, PaginationParams, SuccessResponse
from app.schemas.record import RecordCreate, RecordFilters, RecordResponse, RecordUpdate
from app.services import record_service
from datetime import datetime


router = APIRouter(prefix="/records", tags=["Financial Records"])


@router.post(
    "",
    response_model=RecordResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a financial record (Admin only)",
    description="Create a new income or expense record.",
)
async def create_record(
    data: RecordCreate,
    request: Request,
    admin: User = Depends(role_required(Role.ADMIN)),
):
    record = await record_service.create_record(data, admin, request=request)
    return RecordResponse.model_validate(record, from_attributes=True)


@router.get(
    "",
    response_model=PaginatedResponse[RecordResponse],
    summary="List financial records (Admin, Analyst)",
    description="Get paginated records with filtering by type, category, date range, and search.",
)
async def list_records(
    pagination: PaginationParams = Depends(get_pagination),
    type: Optional[RecordType] = Query(None, description="Filter: income or expense"),
    category: Optional[str] = Query(None, description="Filter by category"),
    date_from: Optional[datetime] = Query(None, description="Filter: records from this date"),
    date_to: Optional[datetime] = Query(None, description="Filter: records until this date"),
    search: Optional[str] = Query(None, max_length=100, description="Search in category/notes"),
    sort_by: str = Query("date", pattern="^(date|amount|category|created_at)$"),
    sort_order: str = Query("desc", pattern="^(asc|desc)$"),
    user: User = Depends(role_required(Role.ADMIN, Role.ANALYST)),
):
    filters = RecordFilters(
        type=type, category=category,
        date_from=date_from, date_to=date_to,
        search=search, sort_by=sort_by, sort_order=sort_order,
    )
    records, total = await record_service.get_records(filters, pagination)
    record_responses = [
        RecordResponse.model_validate(r, from_attributes=True) for r in records
    ]
    return PaginatedResponse.create(record_responses, total, pagination.page, pagination.page_size)


@router.get(
    "/{record_id}",
    response_model=RecordResponse,
    summary="Get a single record (Admin, Analyst)",
)
async def get_record(
    record_id: PydanticObjectId,
    user: User = Depends(role_required(Role.ADMIN, Role.ANALYST)),
):
    record = await record_service.get_record_by_id(record_id)
    return RecordResponse.model_validate(record, from_attributes=True)


@router.patch(
    "/{record_id}",
    response_model=RecordResponse,
    summary="Update a record (Admin only)",
    description="Partially update a financial record. Only provided fields are changed.",
)
async def update_record(
    record_id: PydanticObjectId,
    data: RecordUpdate,
    request: Request,
    admin: User = Depends(role_required(Role.ADMIN)),
):
    record = await record_service.update_record(record_id, data, admin, request=request)
    return RecordResponse.model_validate(record, from_attributes=True)


@router.delete(
    "/{record_id}",
    response_model=SuccessResponse,
    summary="Soft-delete a record (Admin only)",
    description="Marks a record as deleted. The data is retained in the database for audit purposes.",
)
async def delete_record(
    record_id: PydanticObjectId,
    request: Request,
    admin: User = Depends(role_required(Role.ADMIN)),
):
    record = await record_service.soft_delete_record(record_id, admin, request=request)
    return SuccessResponse(
        message="Record has been deleted",
        data={"record_id": str(record.id)},
    )

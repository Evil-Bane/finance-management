"""
Financial records service — CRUD with soft-delete, filtering, search, and pagination.
"""

from datetime import datetime
from typing import List, Optional, Tuple

from beanie import PydanticObjectId
from fastapi import HTTPException, Request, status
from loguru import logger

from app.models.audit_log import AuditAction
from app.models.record import FinancialRecord
from app.models.user import User
from app.schemas.common import PaginationParams
from app.schemas.record import RecordCreate, RecordFilters, RecordUpdate
from app.services.audit_service import log_action


async def create_record(
    data: RecordCreate,
    user: User,
    request: Optional[Request] = None,
) -> FinancialRecord:
    """Create a new financial record."""
    record = FinancialRecord(
        amount=data.amount,
        type=data.type,
        category=data.category,
        date=data.date,
        notes=data.notes,
        creator_id=user.id,
    )
    await record.insert()

    await log_action(
        action=AuditAction.CREATE,
        resource_type="record",
        username=user.username,
        user_id=user.id,
        resource_id=str(record.id),
        details={
            "amount": data.amount,
            "type": data.type.value,
            "category": data.category,
        },
        request=request,
    )

    logger.info(f"Record created: {data.type.value} {data.amount} ({data.category})")
    return record


async def get_records(
    filters: RecordFilters,
    pagination: PaginationParams,
) -> Tuple[List[FinancialRecord], int]:
    """
    List financial records with filtering, search, sorting, and pagination.
    Always excludes soft-deleted records.
    """
    # Base query: exclude soft-deleted records
    query_conditions = {"is_deleted": False}

    # Apply filters
    if filters.type:
        query_conditions["type"] = filters.type.value
    if filters.category:
        query_conditions["category"] = filters.category
    if filters.date_from:
        query_conditions.setdefault("date", {})["$gte"] = filters.date_from
    if filters.date_to:
        query_conditions.setdefault("date", {})["$lte"] = filters.date_to

    # Search in category and notes (case-insensitive)
    if filters.search:
        query_conditions["$or"] = [
            {"category": {"$regex": filters.search, "$options": "i"}},
            {"notes": {"$regex": filters.search, "$options": "i"}},
        ]

    # Sorting
    sort_direction = 1 if filters.sort_order == "asc" else -1
    sort_field = filters.sort_by

    total = await FinancialRecord.find(query_conditions).count()
    records = (
        await FinancialRecord.find(query_conditions)
        .sort([(sort_field, sort_direction)])
        .skip(pagination.skip)
        .limit(pagination.page_size)
        .to_list()
    )

    return records, total


async def get_record_by_id(record_id: PydanticObjectId) -> FinancialRecord:
    """
    Get a single financial record by ID.
    Excludes soft-deleted records.

    Raises:
        HTTPException 404: Record not found or soft-deleted.
    """
    record = await FinancialRecord.get(record_id)
    if not record or record.is_deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Record with id '{record_id}' not found",
        )
    return record


async def update_record(
    record_id: PydanticObjectId,
    data: RecordUpdate,
    user: User,
    request: Optional[Request] = None,
) -> FinancialRecord:
    """
    Partially update a financial record.
    Only provided fields are updated (PATCH semantics).
    """
    record = await get_record_by_id(record_id)

    # Track changes for audit
    changes = {}
    update_data = data.model_dump(exclude_unset=True)

    for field, new_value in update_data.items():
        old_value = getattr(record, field)
        if old_value != new_value:
            # Convert enums to string for JSON serialization in audit
            changes[field] = {
                "from": old_value.value if hasattr(old_value, "value") else old_value,
                "to": new_value.value if hasattr(new_value, "value") else new_value,
            }
            setattr(record, field, new_value)

    if changes:
        record.updated_at = datetime.utcnow()
        record.updated_by = user.id
        await record.save()

        await log_action(
            action=AuditAction.UPDATE,
            resource_type="record",
            username=user.username,
            user_id=user.id,
            resource_id=str(record.id),
            details=changes,
            request=request,
        )

    return record


async def soft_delete_record(
    record_id: PydanticObjectId,
    user: User,
    request: Optional[Request] = None,
) -> FinancialRecord:
    """
    Soft-delete a financial record.
    The record is flagged as deleted but never removed from the database.
    This is critical for financial systems where data must be retained.
    """
    record = await get_record_by_id(record_id)

    record.is_deleted = True
    record.updated_at = datetime.utcnow()
    record.updated_by = user.id
    await record.save()

    await log_action(
        action=AuditAction.DELETE,
        resource_type="record",
        username=user.username,
        user_id=user.id,
        resource_id=str(record.id),
        details={
            "amount": record.amount,
            "type": record.type.value,
            "category": record.category,
            "soft_delete": True,
        },
        request=request,
    )

    logger.info(f"Record soft-deleted: {record.id} by {user.username}")
    return record

"""
Audit service — logs all system mutations for accountability.
Critical for a finance application where every action must be traceable.
"""

from typing import Optional

from beanie import PydanticObjectId
from fastapi import Request
from loguru import logger

from app.models.audit_log import AuditAction, AuditLog


async def log_action(
    action: AuditAction,
    resource_type: str,
    username: str,
    user_id: Optional[PydanticObjectId] = None,
    resource_id: Optional[str] = None,
    details: Optional[dict] = None,
    request: Optional[Request] = None,
) -> AuditLog:
    """
    Create an immutable audit log entry.

    Args:
        action: The type of action performed.
        resource_type: The type of resource affected ("record", "user", "auth").
        username: Username of the actor.
        user_id: Database ID of the actor.
        resource_id: ID of the affected resource.
        details: Additional context (changed fields, old values, etc.).
        request: FastAPI request for IP and request ID extraction.
    """
    ip_address = None
    request_id = None

    if request:
        ip_address = request.client.host if request.client else None
        request_id = getattr(request.state, "request_id", None)

    audit_entry = AuditLog(
        user_id=user_id,
        username=username,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details,
        ip_address=ip_address,
        request_id=request_id,
    )

    await audit_entry.insert()

    logger.info(
        f"AUDIT: {username} -> {action.value} {resource_type}"
        f"{f' ({resource_id})' if resource_id else ''}",
        extra={"request_id": request_id},
    )

    return audit_entry

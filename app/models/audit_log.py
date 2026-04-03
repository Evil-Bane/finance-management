"""
Audit log document model — immutable record of all system actions.
"""

from datetime import datetime
from enum import Enum
from typing import Optional

from beanie import Document, PydanticObjectId
from pydantic import Field
from pymongo import IndexModel


class AuditAction(str, Enum):
    """Types of auditable actions."""
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    LOGIN = "login"
    LOGOUT = "logout"
    LOGIN_FAILED = "login_failed"
    ACCOUNT_LOCKED = "account_locked"
    PASSWORD_CHANGED = "password_changed"
    ROLE_CHANGED = "role_changed"
    USER_DEACTIVATED = "user_deactivated"


class AuditLog(Document):
    """
    Immutable audit log entry for tracking all mutations in the system.

    This is critical for a finance application — every write action
    is recorded with who, what, when, and from where.
    """

    user_id: Optional[PydanticObjectId] = None
    username: str
    action: AuditAction
    resource_type: str  # "record", "user", "auth"
    resource_id: Optional[str] = None
    details: Optional[dict] = None
    ip_address: Optional[str] = None
    request_id: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    class Settings:
        name = "audit_logs"
        indexes = [
            IndexModel([("user_id", 1)]),
            IndexModel([("timestamp", -1)]),
            IndexModel([("action", 1)]),
            IndexModel([("resource_type", 1)]),
        ]

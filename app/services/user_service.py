"""
User management service — admin operations on user accounts.
"""

from datetime import datetime
from typing import List, Optional, Tuple

from beanie import PydanticObjectId
from fastapi import HTTPException, Request, status
from loguru import logger

from app.models.audit_log import AuditAction
from app.models.user import Role, User
from app.schemas.common import PaginationParams
from app.schemas.user import AdminUserCreate, AdminUserUpdate
from app.services.audit_service import log_action
from app.utils.security import hash_password


async def get_users(
    pagination: PaginationParams,
    role_filter: Optional[Role] = None,
    is_active_filter: Optional[bool] = None,
) -> Tuple[List[User], int]:
    """
    List users with pagination and optional filters.
    Returns (users, total_count).
    """
    query = {}
    if role_filter is not None:
        query["role"] = role_filter.value
    if is_active_filter is not None:
        query["is_active"] = is_active_filter

    total = await User.find(query).count()
    users = await User.find(query).skip(pagination.skip).limit(pagination.page_size).to_list()

    return users, total


async def get_user_by_id(user_id: PydanticObjectId) -> User:
    """
    Get a single user by ID.

    Raises:
        HTTPException 404: User not found.
    """
    user = await User.get(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id '{user_id}' not found",
        )
    return user


async def create_user_by_admin(
    data: AdminUserCreate,
    admin: User,
    request: Optional[Request] = None,
) -> User:
    """
    Admin creates a new user with a specific role.

    Raises:
        HTTPException 409: Username or email already exists.
    """
    # Uniqueness checks
    existing = await User.find_one(User.username == data.username)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username already registered",
        )

    existing = await User.find_one(User.email == data.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    user = User(
        username=data.username,
        email=data.email,
        hashed_password=hash_password(data.password),
        role=data.role,
    )
    await user.insert()

    await log_action(
        action=AuditAction.CREATE,
        resource_type="user",
        username=admin.username,
        user_id=admin.id,
        resource_id=str(user.id),
        details={"created_user": data.username, "role": data.role.value},
        request=request,
    )

    logger.info(f"Admin {admin.username} created user: {data.username} (role: {data.role.value})")
    return user


async def update_user(
    user_id: PydanticObjectId,
    data: AdminUserUpdate,
    admin: User,
    request: Optional[Request] = None,
) -> User:
    """
    Admin updates a user's role or active status.

    Raises:
        HTTPException 404: User not found.
        HTTPException 400: Trying to modify own admin account.
    """
    user = await get_user_by_id(user_id)

    # Prevent admin from demoting themselves
    if user.id == admin.id and data.role and data.role != Role.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot change your own admin role",
        )

    changes = {}

    if data.role is not None and data.role != user.role:
        old_role = user.role.value
        user.role = data.role
        changes["role"] = {"from": old_role, "to": data.role.value}

    if data.is_active is not None and data.is_active != user.is_active:
        user.is_active = data.is_active
        changes["is_active"] = {"from": not data.is_active, "to": data.is_active}

    if changes:
        user.updated_at = datetime.utcnow()
        await user.save()

        action = AuditAction.ROLE_CHANGED if "role" in changes else AuditAction.USER_DEACTIVATED
        await log_action(
            action=action,
            resource_type="user",
            username=admin.username,
            user_id=admin.id,
            resource_id=str(user.id),
            details=changes,
            request=request,
        )

    return user


async def deactivate_user(
    user_id: PydanticObjectId,
    admin: User,
    request: Optional[Request] = None,
) -> User:
    """
    Deactivate a user account (soft disable, not delete).

    Raises:
        HTTPException 400: Trying to deactivate own account.
    """
    if user_id == admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot deactivate your own account",
        )

    user = await get_user_by_id(user_id)
    user.is_active = False
    user.updated_at = datetime.utcnow()
    await user.save()

    await log_action(
        action=AuditAction.USER_DEACTIVATED,
        resource_type="user",
        username=admin.username,
        user_id=admin.id,
        resource_id=str(user.id),
        details={"deactivated_user": user.username},
        request=request,
    )

    logger.info(f"Admin {admin.username} deactivated user: {user.username}")
    return user

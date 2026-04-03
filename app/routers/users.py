"""
User management endpoints — Admin only.
"""

from typing import Optional

from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, Query, Request, status

from app.dependencies.auth import role_required
from app.dependencies.pagination import get_pagination
from app.models.user import Role, User
from app.schemas.common import PaginatedResponse, PaginationParams, SuccessResponse
from app.schemas.user import AdminUserCreate, AdminUserUpdate, UserResponse
from app.services import user_service


router = APIRouter(prefix="/users", tags=["User Management"])


@router.get(
    "",
    response_model=PaginatedResponse[UserResponse],
    summary="List all users (Admin only)",
    description="Get a paginated list of all users. Supports filtering by role and active status.",
)
async def list_users(
    pagination: PaginationParams = Depends(get_pagination),
    role: Optional[Role] = Query(None, description="Filter by role"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    admin: User = Depends(role_required(Role.ADMIN)),
):
    users, total = await user_service.get_users(pagination, role, is_active)
    user_responses = [
        UserResponse(
            id=u.id, username=u.username, email=u.email,
            role=u.role, is_active=u.is_active,
            created_at=u.created_at, updated_at=u.updated_at,
        )
        for u in users
    ]
    return PaginatedResponse.create(user_responses, total, pagination.page, pagination.page_size)


@router.post(
    "",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a user (Admin only)",
    description="Admin creates a new user with a specified role.",
)
async def create_user(
    data: AdminUserCreate,
    request: Request,
    admin: User = Depends(role_required(Role.ADMIN)),
):
    user = await user_service.create_user_by_admin(data, admin, request=request)
    return UserResponse(
        id=user.id, username=user.username, email=user.email,
        role=user.role, is_active=user.is_active,
        created_at=user.created_at, updated_at=user.updated_at,
    )


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    summary="Get user details (Admin only)",
)
async def get_user(
    user_id: PydanticObjectId,
    admin: User = Depends(role_required(Role.ADMIN)),
):
    user = await user_service.get_user_by_id(user_id)
    return UserResponse(
        id=user.id, username=user.username, email=user.email,
        role=user.role, is_active=user.is_active,
        created_at=user.created_at, updated_at=user.updated_at,
    )


@router.patch(
    "/{user_id}",
    response_model=UserResponse,
    summary="Update user role/status (Admin only)",
    description="Update a user's role or active status. Cannot demote yourself.",
)
async def update_user(
    user_id: PydanticObjectId,
    data: AdminUserUpdate,
    request: Request,
    admin: User = Depends(role_required(Role.ADMIN)),
):
    user = await user_service.update_user(user_id, data, admin, request=request)
    return UserResponse(
        id=user.id, username=user.username, email=user.email,
        role=user.role, is_active=user.is_active,
        created_at=user.created_at, updated_at=user.updated_at,
    )


@router.delete(
    "/{user_id}",
    response_model=SuccessResponse,
    summary="Deactivate a user (Admin only)",
    description="Deactivate a user account. Cannot deactivate yourself.",
)
async def delete_user(
    user_id: PydanticObjectId,
    request: Request,
    admin: User = Depends(role_required(Role.ADMIN)),
):
    user = await user_service.deactivate_user(user_id, admin, request=request)
    return SuccessResponse(
        message=f"User '{user.username}' has been deactivated",
        data={"user_id": str(user.id)},
    )

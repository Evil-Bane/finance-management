"""
Authentication dependencies for FastAPI's dependency injection system.
Provides reusable auth checks: token validation, user extraction, and role enforcement.
"""

from typing import List

from beanie import PydanticObjectId
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError

from app.models.user import Role, User
from app.utils.security import decode_token


# HTTP Bearer scheme — extracts token from "Authorization: Bearer <token>" header
_bearer_scheme = HTTPBearer(auto_error=True)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme),
) -> User:
    """
    Extract and validate the current user from the JWT access token.

    Flow:
    1. Extract token from Authorization header
    2. Decode and validate JWT
    3. Verify token type is "access"
    4. Look up user in database
    5. Verify user exists and is active

    Raises:
        HTTPException 401: Invalid/expired token or user not found
        HTTPException 403: Account deactivated
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        token = credentials.credentials
        payload = decode_token(token)

        # Verify this is an access token, not a refresh token
        if payload.get("type") != "access":
            raise credentials_exception

        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception

    except JWTError:
        raise credentials_exception

    # Look up user in database
    user = await User.get(PydanticObjectId(user_id))
    if user is None:
        raise credentials_exception

    # Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account has been deactivated. Contact an administrator.",
        )

    return user


def role_required(*allowed_roles: Role):
    """
    Factory that returns a dependency enforcing role-based access.

    Usage:
        @router.post("/records", dependencies=[Depends(role_required(Role.ADMIN))])
        async def create_record(...):
            ...

    Or inject the user:
        @router.get("/records")
        async def list_records(user: User = Depends(role_required(Role.ADMIN, Role.ANALYST))):
            ...
    """

    async def _role_checker(
        current_user: User = Depends(get_current_user),
    ) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required role(s): {', '.join(r.value for r in allowed_roles)}. "
                       f"Your role: {current_user.role.value}.",
            )
        return current_user

    return _role_checker

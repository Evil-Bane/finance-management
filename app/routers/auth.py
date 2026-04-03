"""
Authentication endpoints: register, login, refresh, logout, me.
"""

from fastapi import APIRouter, Depends, Request, Response, status
from loguru import logger

from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.common import SuccessResponse
from app.schemas.user import UserResponse
from app.services import auth_service


router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    description="Create a new user account. Default role is Viewer. "
                "Password must meet strength requirements.",
)
async def register(data: RegisterRequest, request: Request):
    user = await auth_service.register_user(data, request=request)
    return UserResponse(
        id=user.id,
        username=user.username,
        email=user.email,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login and get access token",
    description="Authenticate with username and password. "
                "Returns access token in body and sets refresh token as HttpOnly cookie.",
)
async def login(data: LoginRequest, response: Response, request: Request):
    return await auth_service.authenticate_user(data, response=response, request=request)


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Refresh access token",
    description="Get a new access token using the refresh token cookie. "
                "No body required — the refresh token is read from the HttpOnly cookie.",
)
async def refresh(request: Request, response: Response):
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token not found. Please login again.",
        )
    return await auth_service.refresh_access_token(refresh_token, response=response)


@router.post(
    "/logout",
    response_model=SuccessResponse,
    summary="Logout and invalidate tokens",
    description="Blacklists the refresh token and clears auth cookies.",
)
async def logout(
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
):
    refresh_token = request.cookies.get("refresh_token", "")
    await auth_service.logout_user(
        refresh_token=refresh_token,
        user=current_user,
        response=response,
        request=request,
    )
    return SuccessResponse(message="Successfully logged out")


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user profile",
    description="Returns the profile of the currently authenticated user.",
)
async def me(current_user: User = Depends(get_current_user)):
    return UserResponse(
        id=current_user.id,
        username=current_user.username,
        email=current_user.email,
        role=current_user.role,
        is_active=current_user.is_active,
        created_at=current_user.created_at,
        updated_at=current_user.updated_at,
    )

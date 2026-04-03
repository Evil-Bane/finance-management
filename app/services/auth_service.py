"""
Authentication service — handles registration, login, token management,
account lockout, and logout with token blacklisting.
"""

from datetime import datetime, timedelta
from typing import Optional

from beanie import PydanticObjectId
from fastapi import HTTPException, Request, Response, status
from jose import JWTError
from loguru import logger

from app.config import settings
from app.middleware.csrf import generate_csrf_token
from app.models.audit_log import AuditAction
from app.models.token_blacklist import BlacklistedToken
from app.models.user import Role, User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.services.audit_service import log_action
from app.utils.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


# ── Registration ─────────────────────────────────────────────

async def register_user(
    data: RegisterRequest,
    request: Optional[Request] = None,
) -> User:
    """
    Register a new user.

    Steps:
    1. Check username uniqueness
    2. Check email uniqueness
    3. Hash password with Argon2
    4. Create user with default Viewer role
    5. Log the action

    Raises:
        HTTPException 409: Username or email already exists.
    """
    # Check for existing username
    existing = await User.find_one(User.username == data.username)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username already registered",
        )

    # Check for existing email
    existing = await User.find_one(User.email == data.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    # Create user
    user = User(
        username=data.username,
        email=data.email,
        hashed_password=hash_password(data.password),
        role=Role.VIEWER,
    )
    await user.insert()

    # Audit log
    await log_action(
        action=AuditAction.CREATE,
        resource_type="user",
        username=data.username,
        user_id=user.id,
        resource_id=str(user.id),
        details={"role": user.role.value},
        request=request,
    )

    logger.info(f"New user registered: {data.username}")
    return user


# ── Login ────────────────────────────────────────────────────

async def authenticate_user(
    data: LoginRequest,
    response: Response,
    request: Optional[Request] = None,
) -> TokenResponse:
    """
    Authenticate user and issue tokens.

    Flow:
    1. Look up user by username
    2. Check account lockout
    3. Verify password
    4. Reset failed attempts on success / increment on failure
    5. Generate access token (in response body)
    6. Generate refresh token (in HttpOnly cookie)
    7. Generate CSRF token (in readable cookie)

    Raises:
        HTTPException 401: Invalid credentials
        HTTPException 423: Account locked
    """
    # Find user
    user = await User.find_one(User.username == data.username)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    # Check if account is locked
    if user.locked_until and user.locked_until > datetime.utcnow():
        remaining = (user.locked_until - datetime.utcnow()).seconds // 60
        await log_action(
            action=AuditAction.LOGIN_FAILED,
            resource_type="auth",
            username=data.username,
            user_id=user.id,
            details={"reason": "account_locked", "locked_until": str(user.locked_until)},
            request=request,
        )
        raise HTTPException(
            status_code=status.HTTP_423_LOCKED,
            detail=f"Account is locked. Try again in {remaining + 1} minute(s).",
        )

    # Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account has been deactivated. Contact an administrator.",
        )

    # Verify password
    if not verify_password(data.password, user.hashed_password):
        await _handle_failed_login(user, request)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    # Successful login — reset failed attempts
    user.failed_login_attempts = 0
    user.locked_until = None
    user.updated_at = datetime.utcnow()
    await user.save()

    # Generate tokens
    token_data = {"sub": str(user.id), "role": user.role.value}

    access_token = create_access_token(token_data)
    refresh_token, jti, expires_at = create_refresh_token(token_data)

    # Set refresh token as HttpOnly cookie
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,         # JS cannot access this cookie
        secure=False,          # Set to True in production (requires HTTPS)
        samesite="lax",        # Protects against CSRF
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        path="/api/v1/auth",   # Only sent to auth endpoints
    )

    # Set CSRF token as readable cookie (for double-submit protection)
    csrf_token = generate_csrf_token()
    response.set_cookie(
        key="csrf_token",
        value=csrf_token,
        httponly=False,         # JS needs to read this
        secure=False,          # Set to True in production
        samesite="lax",
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        path="/",
    )

    # Audit log
    await log_action(
        action=AuditAction.LOGIN,
        resource_type="auth",
        username=user.username,
        user_id=user.id,
        request=request,
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


async def _handle_failed_login(user: User, request: Optional[Request] = None) -> None:
    """Increment failed login attempts and lock account if threshold exceeded."""
    user.failed_login_attempts += 1
    user.updated_at = datetime.utcnow()

    if user.failed_login_attempts >= settings.MAX_LOGIN_ATTEMPTS:
        user.locked_until = datetime.utcnow() + timedelta(
            minutes=settings.LOCKOUT_DURATION_MINUTES
        )
        await user.save()

        await log_action(
            action=AuditAction.ACCOUNT_LOCKED,
            resource_type="auth",
            username=user.username,
            user_id=user.id,
            details={
                "failed_attempts": user.failed_login_attempts,
                "locked_until": str(user.locked_until),
            },
            request=request,
        )
        logger.warning(f"Account locked: {user.username} (too many failed attempts)")
    else:
        await user.save()

        await log_action(
            action=AuditAction.LOGIN_FAILED,
            resource_type="auth",
            username=user.username,
            user_id=user.id,
            details={"failed_attempts": user.failed_login_attempts},
            request=request,
        )


# ── Token Refresh ────────────────────────────────────────────

async def refresh_access_token(
    refresh_token: str,
    response: Response,
) -> TokenResponse:
    """
    Issue a new access token using a valid refresh token.

    Validates:
    1. Token is decodable and not expired
    2. Token type is "refresh"
    3. Token is not blacklisted
    4. User still exists and is active

    Raises:
        HTTPException 401: Invalid or blacklisted token
    """
    try:
        payload = decode_token(refresh_token)
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
        )

    # Check blacklist
    jti = payload.get("jti")
    blacklisted = await BlacklistedToken.find_one(BlacklistedToken.token_jti == jti)
    if blacklisted:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked",
        )

    # Verify user
    user_id = payload.get("sub")
    user = await User.get(PydanticObjectId(user_id))
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or deactivated",
        )

    # Issue new access token
    token_data = {"sub": str(user.id), "role": user.role.value}
    new_access_token = create_access_token(token_data)

    return TokenResponse(
        access_token=new_access_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


# ── Logout ───────────────────────────────────────────────────

async def logout_user(
    refresh_token: str,
    user: User,
    response: Response,
    request: Optional[Request] = None,
) -> None:
    """
    Logout by blacklisting the refresh token and clearing cookies.
    """
    try:
        payload = decode_token(refresh_token)
        jti = payload.get("jti")
        exp = datetime.utcfromtimestamp(payload.get("exp", 0))

        # Blacklist the token
        blacklisted = BlacklistedToken(
            token_jti=jti,
            user_id=user.id,
            expires_at=exp,
        )
        await blacklisted.insert()

    except (JWTError, Exception) as e:
        logger.warning(f"Could not blacklist token during logout: {e}")

    # Clear cookies regardless
    response.delete_cookie("refresh_token", path="/api/v1/auth")
    response.delete_cookie("csrf_token", path="/")

    # Audit log
    await log_action(
        action=AuditAction.LOGOUT,
        resource_type="auth",
        username=user.username,
        user_id=user.id,
        request=request,
    )

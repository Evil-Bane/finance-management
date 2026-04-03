"""
CSRF protection middleware for cookie-based authentication.
Since refresh tokens are stored in HttpOnly cookies, we need CSRF protection
on state-changing endpoints (POST, PUT, PATCH, DELETE).
"""

import secrets

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, Response


# Methods that require CSRF validation when cookies are present
_UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}

# Paths exempt from CSRF (public endpoints, token endpoints that use their own auth)
_CSRF_EXEMPT_PATHS = {
    "/api/v1/auth/login",
    "/api/v1/auth/register",
    "/api/v1/auth/logout",     # Uses Bearer token, not cookie auth
    "/api/v1/auth/refresh",    # Explicitly reads the cookie in the handler
    "/docs",
    "/redoc",
    "/openapi.json",
    "/api/v1/health",
}


class CSRFMiddleware(BaseHTTPMiddleware):
    """
    Double-submit cookie CSRF protection.

    How it works:
    1. On login, the server sets a `csrf_token` cookie (readable by JS).
    2. For state-changing requests, the client must include the CSRF token
       in the `X-CSRF-Token` header.
    3. The middleware validates that the header matches the cookie.

    This prevents cross-site request forgery because:
    - A malicious site can send cookies (automatic), but...
    - It cannot read the csrf_token cookie (SameSite + origin policy), so...
    - It cannot set the X-CSRF-Token header correctly.
    """

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        # Skip for safe methods and exempt paths
        if request.method not in _UNSAFE_METHODS:
            return await call_next(request)

        if request.url.path in _CSRF_EXEMPT_PATHS:
            return await call_next(request)

        # Only enforce CSRF if the request has a refresh_token cookie
        # (indicates cookie-based auth is being used)
        refresh_cookie = request.cookies.get("refresh_token")
        if refresh_cookie:
            csrf_cookie = request.cookies.get("csrf_token")
            csrf_header = request.headers.get("X-CSRF-Token")

            if not csrf_cookie or not csrf_header:
                # Use JSONResponse—HTTPException doesn't work inside BaseHTTPMiddleware
                return JSONResponse(
                    status_code=403,
                    content={
                        "error": True,
                        "detail": "CSRF token missing. Include X-CSRF-Token header.",
                    },
                )

            if not secrets.compare_digest(csrf_cookie, csrf_header):
                return JSONResponse(
                    status_code=403,
                    content={
                        "error": True,
                        "detail": "CSRF token mismatch.",
                    },
                )

        return await call_next(request)


def generate_csrf_token() -> str:
    """Generate a cryptographically secure CSRF token."""
    return secrets.token_urlsafe(32)

"""
Request ID middleware.
Assigns a unique UUID to every request for tracing and debugging.
"""

import uuid

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response
from loguru import logger


class RequestIDMiddleware(BaseHTTPMiddleware):
    """
    Assigns a unique request ID (UUID4) to every incoming request.

    - Stored in `request.state.request_id` for use in handlers and services.
    - Returned in `X-Request-ID` response header for client-side tracing.
    - Attached to loguru context for structured, traceable logs.
    """

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        # Generate or use client-provided request ID
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request.state.request_id = request_id

        # Add to loguru context for all log messages during this request
        with logger.contextualize(request_id=request_id):
            logger.info(
                f"{request.method} {request.url.path}",
                extra={"client_ip": request.client.host if request.client else "unknown"},
            )
            response = await call_next(request)

        # Echo request ID in response header
        response.headers["X-Request-ID"] = request_id
        return response

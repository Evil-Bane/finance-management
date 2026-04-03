"""
Global exception handlers for the FastAPI application.
Ensures all errors return a consistent JSON format with request tracing.
"""

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from loguru import logger


def register_exception_handlers(app: FastAPI) -> None:
    """Register all global exception handlers on the FastAPI app."""

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        """Handle HTTP exceptions (401, 403, 404, 429, etc.)."""
        request_id = getattr(request.state, "request_id", None)
        logger.warning(
            f"HTTP {exc.status_code}: {exc.detail}",
            extra={"request_id": request_id, "path": request.url.path},
        )
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": True,
                "detail": exc.detail,
                "status_code": exc.status_code,
                "request_id": request_id,
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        """
        Handle Pydantic validation errors with field-level detail.
        Returns 422 with a human-readable breakdown of what went wrong.
        """
        request_id = getattr(request.state, "request_id", None)

        # Transform Pydantic errors into a cleaner format
        errors = []
        for error in exc.errors():
            field = " → ".join(str(loc) for loc in error["loc"] if loc != "body")
            errors.append({
                "field": field,
                "message": error["msg"],
                "type": error["type"],
            })

        logger.warning(
            f"Validation error: {len(errors)} field(s)",
            extra={"request_id": request_id, "errors": errors},
        )

        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error": True,
                "detail": "Validation failed",
                "errors": errors,
                "status_code": 422,
                "request_id": request_id,
            },
        )

    @app.exception_handler(Exception)
    async def generic_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        """
        Catch-all for unhandled exceptions.
        Logs the full traceback but returns a safe message to the client.
        NEVER leak internal error details to the response.
        """
        request_id = getattr(request.state, "request_id", None)
        logger.exception(
            f"Unhandled exception: {type(exc).__name__}",
            extra={"request_id": request_id, "path": request.url.path},
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": True,
                "detail": "An internal server error occurred. Please try again later.",
                "status_code": 500,
                "request_id": request_id,
            },
        )

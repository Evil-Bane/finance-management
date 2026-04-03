"""
Health check endpoint — verifies app and database connectivity.
"""

from fastapi import APIRouter

from app.database import check_db_health


router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    summary="Health check",
    description="Returns the health status of the application and database.",
)
async def health_check():
    db_healthy = await check_db_health()
    return {
        "status": "healthy" if db_healthy else "degraded",
        "database": "connected" if db_healthy else "disconnected",
        "version": "1.0.0",
    }

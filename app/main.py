"""
FastAPI Application Factory
Configures the app with middleware, routers, exception handlers, and rate limiting.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.config import settings
from app.database import init_db, close_db
from app.exceptions.handlers import register_exception_handlers
from app.middleware.csrf import CSRFMiddleware
from app.middleware.request_id import RequestIDMiddleware
from app.middleware.security_headers import SecurityHeadersMiddleware
from app.routers import auth, users, records, dashboard, health


# ── Rate Limiter ─────────────────────────────────────────────

limiter = Limiter(key_func=get_remote_address)


# ── App Lifespan ─────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan:
    - Startup: Connect to MongoDB, initialize Beanie
    - Shutdown: Close MongoDB connection
    """
    logger.info("Starting Finance Management API...")
    logger.info(f"Environment: {settings.APP_ENV}")
    logger.info(f"Database: {settings.DATABASE_NAME}")
    await init_db()
    logger.success("Database connected successfully")
    yield
    logger.info("Shutting down...")
    await close_db()
    logger.info("Database connection closed")


# ── App Creation ─────────────────────────────────────────────

app = FastAPI(
    title="Finance Management API",
    description=(
        "A high-performance, async REST API for managing financial records, "
        "enforcing role-based access control (RBAC), and serving aggregated "
        "dashboard analytics.\n\n"
        "## Features\n"
        "- **JWT Authentication** with HttpOnly cookie refresh tokens\n"
        "- **Role-Based Access Control** (Admin, Analyst, Viewer)\n"
        "- **Financial Records CRUD** with soft-delete\n"
        "- **Dashboard Analytics** via MongoDB Aggregation Pipelines\n"
        "- **Audit Logging** for all mutations\n"
        "- **Rate Limiting**, **CSRF Protection**, **Security Headers**\n"
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)


# ── Rate Limiter State ───────────────────────────────────────

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


# ── Middleware Stack ─────────────────────────────────────────
# Order matters! Outermost (first added) runs first on request.

# 1. Request ID — must be first to tag all subsequent logs
app.add_middleware(RequestIDMiddleware)

# 2. Security Headers — add security headers to all responses
app.add_middleware(SecurityHeadersMiddleware)

# 3. CSRF — protect state-changing cookie-authenticated requests
app.add_middleware(CSRFMiddleware)

# 4. CORS — handle cross-origin requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID"],
)


# ── Exception Handlers ──────────────────────────────────────

register_exception_handlers(app)


# ── Routers ──────────────────────────────────────────────────

API_V1_PREFIX = "/api/v1"

app.include_router(health.router, prefix=API_V1_PREFIX)
app.include_router(auth.router, prefix=API_V1_PREFIX)
app.include_router(users.router, prefix=API_V1_PREFIX)
app.include_router(records.router, prefix=API_V1_PREFIX)
app.include_router(dashboard.router, prefix=API_V1_PREFIX)


# ── Root ─────────────────────────────────────────────────────

@app.get("/", tags=["Root"])
async def root():
    """API root — redirect to docs."""
    return {
        "message": "Finance Management API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": f"{API_V1_PREFIX}/health",
    }

"""
HUEY API — Main Application Factory

This is the entry point. Uvicorn loads app.main:app.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

import structlog

from app.config import settings

# ── Structured Logging ───────────────────────────────────
structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.dev.ConsoleRenderer() if settings.is_development
        else structlog.processors.JSONRenderer(),
    ],
    logger_factory=structlog.PrintLoggerFactory(),
)

logger = structlog.get_logger()

# ── Rate Limiter ─────────────────────────────────────────
limiter = Limiter(key_func=get_remote_address)


# ── Lifespan (startup/shutdown) ──────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Run on startup and shutdown."""
    logger.info("huey_startup", env=settings.app_env)
    yield
    logger.info("huey_shutdown")


# ── Create App ───────────────────────────────────────────
app = FastAPI(
    title=settings.app_name,
    description="University Workforce & Community Service Platform",
    version="0.1.0",
    docs_url="/docs" if settings.is_development else None,
    redoc_url="/redoc" if settings.is_development else None,
    lifespan=lifespan,
)

# ── Middleware ───────────────────────────────────────────
app.state.limiter = limiter

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
    max_age=600,
)


# ── Exception Handlers ──────────────────────────────────
@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    logger.warning("rate_limit_exceeded", path=request.url.path, client=request.client.host)
    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content={"detail": "Too many requests. Please slow down."},
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    logger.error("unhandled_exception", path=request.url.path, error=str(exc), exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An internal error occurred. Please try again."},
    )


# ── Routers ─────────────────────────────────────────────
from app.auth.router import router as auth_router  # noqa: E402

app.include_router(auth_router, prefix=settings.api_v1_prefix)


# ── Health Check ─────────────────────────────────────────
@app.get(f"{settings.api_v1_prefix}/health", tags=["System"])
async def health_check():
    """Health check for Docker, Nginx, and load balancers."""
    return {
        "status": "healthy",
        "app": settings.app_name,
        "version": "0.1.0",
    }

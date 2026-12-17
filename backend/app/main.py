"""FastAPI application factory, middleware, routing, and lifecycle hooks."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import cast

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import get_settings
from app.db import create_tables
from app.routers import (
    auth_router,
    chat_router,
    geocode_router,
    health_router,
    helplines_router,
    hospitals_router,
    journal_router,
    me_router,
    mood_router,
    nutrition_router,
    resources_router,
    screening_router,
)
from app.services.encryption import init_encryption

settings = get_settings()
limiter = Limiter(key_func=get_remote_address)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Inject hardened HTTP security headers on all responses."""

    async def dispatch(self, request: Request, call_next) -> Response:  # type: ignore[no-untyped-def]
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        path = request.url.path
        if path in ("/docs", "/redoc", "/openapi.json") or path.startswith("/docs"):
            response.headers["Content-Security-Policy"] = (
                "default-src 'self' https://cdn.jsdelivr.net https://fastapi.tiangolo.com; "
                "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                "img-src 'self' data: https://fastapi.tiangolo.com; "
                "worker-src 'self' blob:;"
            )
        else:
            response.headers["Content-Security-Policy"] = "default-src 'self'"

        if settings.is_production:
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains; preload"
            )
        return cast(Response, response)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Startup and shutdown lifecycle manager."""
    # 1. Initialize field-level encryption with configured key
    if settings.encryption_key:
        init_encryption(settings.encryption_key)

    # 2. Ensure database tables exist (development/first run)
    await create_tables()

    # 3. Load trained ML classifiers in a background thread at server start
    from app.services.distress import load_distress_model
    from app.services.emotion import load_emotion_model

    load_distress_model(background=True)
    load_emotion_model(background=True)

    yield

    # Shutdown logic (if any)


def create_app() -> FastAPI:
    """Instantiate and configure the FastAPI application."""
    app = FastAPI(
        title="Sahhay API",
        description="Multilingual Mental Health Support Companion API",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # State & Rate Limiting
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)  # type: ignore[arg-type]
    app.add_middleware(SlowAPIMiddleware)

    # Security Headers
    app.add_middleware(SecurityHeadersMiddleware)

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    # Mount API Routers under /api
    api_prefix = "/api"
    app.include_router(auth_router, prefix=api_prefix)
    app.include_router(me_router, prefix=api_prefix)
    app.include_router(chat_router, prefix=api_prefix)
    app.include_router(mood_router, prefix=api_prefix)
    app.include_router(nutrition_router, prefix=api_prefix)
    app.include_router(journal_router, prefix=api_prefix)
    app.include_router(screening_router, prefix=api_prefix)
    app.include_router(resources_router, prefix=api_prefix)
    app.include_router(helplines_router, prefix=api_prefix)
    app.include_router(hospitals_router, prefix=api_prefix)
    app.include_router(geocode_router, prefix=api_prefix)
    app.include_router(health_router, prefix=api_prefix)
    # Also expose /health at root for health checks
    app.include_router(health_router)

    return app


app = create_app()

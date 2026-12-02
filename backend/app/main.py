"""
Air-UP FastAPI Application
Main entry point with middleware, CORS, rate limiting, and route registration.
"""
from __future__ import annotations
import logging
import time
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.database.session import init_db
from app.orchestrator.orchestrator import AgentOrchestrator

# ─── Logging ─────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("airup")

# ─── Application State ────────────────────────────────────────────────────────
orchestrator: AgentOrchestrator | None = None


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    global orchestrator
    logger.info("▶ Air-UP starting up...")
    # Initialize database
    await init_db()
    logger.info("✓ Database initialized")
    # Initialize orchestrator (and all agents)
    orchestrator = AgentOrchestrator()
    app.state.orchestrator = orchestrator
    logger.info("✓ Agent orchestrator ready")
    yield
    # Shutdown
    if orchestrator:
        await orchestrator.close()
    logger.info("■ Air-UP shut down cleanly")


# ─── FastAPI App ──────────────────────────────────────────────────────────────
app = FastAPI(
    title="Air-UP API",
    description="The Daily Air Quality Action Agent – powered by IBM Granite",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# ─── Middleware ───────────────────────────────────────────────────────────────
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_request_timing(request: Request, call_next):
    start = time.perf_counter()
    response: Response = await call_next(request)
    duration_ms = (time.perf_counter() - start) * 1000
    response.headers["X-Response-Time-Ms"] = f"{duration_ms:.1f}"
    return response


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response: Response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


# ─── Global Exception Handler ─────────────────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error": "An internal error occurred. Please try again later."},
    )


# ─── Routers ─────────────────────────────────────────────────────────────────
from app.api import health, aqi, recommendations, alerts, chat, reports, auth

app.include_router(health.router, prefix="/api", tags=["Health"])
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(aqi.router, prefix="/api/aqi", tags=["AQI Data"])
app.include_router(recommendations.router, prefix="/api/recommendations", tags=["Recommendations"])
app.include_router(alerts.router, prefix="/api/alerts", tags=["Alerts"])
app.include_router(chat.router, prefix="/api/chat", tags=["AI Chat"])
app.include_router(reports.router, prefix="/api/reports", tags=["Reports"])


@app.get("/", include_in_schema=False)
async def root():
    return {
        "app": "Air-UP",
        "tagline": "Don't Just Know Your Air. Act on It.",
        "version": "1.0.0",
        "docs": "/api/docs",
    }

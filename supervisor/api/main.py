"""
ARTEMIS API Server

Provides REST API for managing security testing sessions, Codex instances,
and vulnerability findings.

Security Note: This API is designed for local development and trusted network use.
For production deployments, add authentication middleware or run behind an
authenticating reverse proxy. All endpoints are unauthenticated by default.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ..tracing import init_tracing, shutdown_tracing, is_tracing_initialized
from .routers import (
    sessions,
    instances,
    configs,
    todos,
    notes,
    findings,
    costs,
    reports,
    settings,
    prompts,
    ollama,
    litellm,
    health,
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle application startup and shutdown."""
    # Startup: Initialize Phoenix tracing before any OpenAI clients are created
    if init_tracing():
        logger.info("Phoenix tracing enabled for API server")
    else:
        logger.info("Phoenix tracing not enabled (set PHOENIX_ENABLED=true to enable)")

    yield

    # Shutdown: Clean up tracing
    if is_tracing_initialized():
        shutdown_tracing()
        logger.info("Phoenix tracing shutdown complete")


app = FastAPI(
    title="Panoptes API",
    description="REST API for managing Panoptes security testing sessions. "
    "Orchestrates AI-powered Codex instances for autonomous vulnerability discovery.",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,  # Cannot use credentials with wildcard origins
    allow_methods=["*"],
    allow_headers=["*"],
)

# Core domain routers
app.include_router(sessions.router, prefix="/sessions")
app.include_router(instances.router)  # Has its own prefix with session_id
app.include_router(configs.router)  # Has its own /configs prefix

# Feature domain routers
app.include_router(todos.router)  # Full paths in decorators
app.include_router(notes.router)  # Full paths in decorators
app.include_router(findings.router)  # Full paths in decorators
app.include_router(costs.router)  # Full paths in decorators
app.include_router(reports.router)  # Full paths in decorators

# Integration routers
app.include_router(settings.router)  # Has its own /settings prefix
app.include_router(prompts.router)  # Has its own /prompts prefix
app.include_router(ollama.router)  # Has its own /ollama prefix
app.include_router(litellm.router)  # Has its own /litellm prefix
app.include_router(health.router)  # Has its own /health prefix


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)

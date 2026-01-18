"""Health router for health check and tracing status."""

from fastapi import APIRouter

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("")
async def health_check():
    """
    Health check endpoint with tracing status.

    Returns service health status and Phoenix tracing configuration.
    """
    from ...tracing import (
        get_collector_endpoint,
        is_tracing_enabled,
        is_tracing_initialized,
    )

    return {
        "status": "healthy",
        "tracing": {
            "enabled": is_tracing_enabled(),
            "initialized": is_tracing_initialized(),
            "endpoint": get_collector_endpoint() if is_tracing_enabled() else None,
        },
    }

#!/usr/bin/env python3
"""OpenTelemetry tracing setup for LLM observability with Arize Phoenix."""

import logging
import os

logger = logging.getLogger(__name__)

# Flag to track if tracing has been initialized
_tracing_initialized = False


def is_tracing_enabled() -> bool:
    """Check if Phoenix tracing is enabled via environment variable."""
    enabled = os.getenv("PHOENIX_ENABLED", "").lower() in ("true", "1", "yes")
    logger.debug(
        f"Phoenix tracing enabled check: PHOENIX_ENABLED={os.getenv('PHOENIX_ENABLED')!r} -> {enabled}"
    )
    return enabled


def get_collector_endpoint() -> str:
    """Get the Phoenix collector endpoint from environment."""
    endpoint = os.getenv("PHOENIX_COLLECTOR_ENDPOINT", "http://localhost:4317")
    logger.debug(f"Phoenix collector endpoint: {endpoint}")
    return endpoint


def init_tracing(service_name: str = "artemis-supervisor") -> bool:
    """
    Initialize OpenTelemetry tracing with Phoenix.

    This function sets up OpenTelemetry with the OpenInference instrumentation
    for OpenAI, sending traces to the configured Phoenix collector.

    Args:
        service_name: Name of the service for trace identification.

    Returns:
        True if tracing was successfully initialized, False otherwise.
    """
    global _tracing_initialized

    if _tracing_initialized:
        logger.debug("Tracing already initialized, skipping")
        return True

    if not is_tracing_enabled():
        logger.info("Phoenix tracing disabled (PHOENIX_ENABLED not set)")
        return False

    try:
        logger.debug("Importing OpenTelemetry dependencies...")
        from opentelemetry import trace
        from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import (
            OTLPSpanExporter,
        )
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor
        from openinference.instrumentation.openai import OpenAIInstrumentor

        logger.debug("OpenTelemetry imports successful")

        endpoint = get_collector_endpoint()

        logger.debug(f"Creating tracer provider with service name: {service_name}")
        resource = Resource.create({"service.name": service_name})
        tracer_provider = TracerProvider(resource=resource)

        logger.debug(f"Creating OTLP exporter for endpoint: {endpoint}")
        otlp_exporter = OTLPSpanExporter(endpoint=endpoint, insecure=True)
        span_processor = BatchSpanProcessor(otlp_exporter)
        tracer_provider.add_span_processor(span_processor)

        logger.debug("Setting global tracer provider")
        trace.set_tracer_provider(tracer_provider)

        logger.debug("Instrumenting OpenAI client...")
        instrumentor = OpenAIInstrumentor()
        # Check if already instrumented to avoid double instrumentation
        if not instrumentor.is_instrumented_by_opentelemetry:
            instrumentor.instrument(tracer_provider=tracer_provider)
            logger.debug("OpenAI instrumentation applied successfully")
        else:
            logger.debug("OpenAI already instrumented, skipping")

        _tracing_initialized = True
        logger.info(f"Phoenix tracing initialized, sending to {endpoint}")
        return True

    except ImportError as e:
        logger.warning(
            f"Tracing dependencies not installed: {e}. "
            "Install with: pip install opentelemetry-sdk opentelemetry-exporter-otlp "
            "openinference-instrumentation-openai"
        )
        return False
    except (AttributeError, RuntimeError, ValueError) as e:
        logger.error(f"Failed to initialize Phoenix tracing: {e}", exc_info=True)
        return False


def shutdown_tracing() -> None:
    """Shutdown the tracing provider gracefully."""
    global _tracing_initialized

    if not _tracing_initialized:
        logger.debug("Tracing not initialized, nothing to shutdown")
        return

    try:
        from opentelemetry import trace

        provider = trace.get_tracer_provider()
        if hasattr(provider, "shutdown"):
            provider.shutdown()
            logger.info("Phoenix tracing shutdown complete")
        else:
            logger.debug("Tracer provider does not have shutdown method")
    except (ImportError, AttributeError, RuntimeError) as e:
        logger.error(f"Error shutting down tracing: {e}")
    finally:
        _tracing_initialized = False


def is_tracing_initialized() -> bool:
    """Check if tracing has been successfully initialized."""
    return _tracing_initialized

#!/usr/bin/env python3
"""OpenTelemetry tracing setup for LLM observability with Arize Phoenix."""

import logging
import os

# Flag to track if tracing has been initialized
_tracing_initialized = False


def is_tracing_enabled() -> bool:
    """Check if Phoenix tracing is enabled via environment variable."""
    return os.getenv("PHOENIX_ENABLED", "").lower() in ("true", "1", "yes")


def get_collector_endpoint() -> str:
    """Get the Phoenix collector endpoint from environment."""
    return os.getenv("PHOENIX_COLLECTOR_ENDPOINT", "http://localhost:4317")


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
        logging.debug("Tracing already initialized, skipping")
        return True

    if not is_tracing_enabled():
        logging.info("Phoenix tracing disabled (PHOENIX_ENABLED not set)")
        return False

    try:
        from opentelemetry import trace
        from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import (
            OTLPSpanExporter,
        )
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor
        from openinference.instrumentation.openai import OpenAIInstrumentor

        endpoint = get_collector_endpoint()

        resource = Resource.create({"service.name": service_name})
        tracer_provider = TracerProvider(resource=resource)

        otlp_exporter = OTLPSpanExporter(endpoint=endpoint, insecure=True)
        span_processor = BatchSpanProcessor(otlp_exporter)
        tracer_provider.add_span_processor(span_processor)

        trace.set_tracer_provider(tracer_provider)

        OpenAIInstrumentor().instrument()

        _tracing_initialized = True
        logging.info(f"Phoenix tracing initialized, sending to {endpoint}")
        return True

    except ImportError as e:
        logging.warning(
            f"Tracing dependencies not installed: {e}. "
            "Install with: pip install opentelemetry-sdk opentelemetry-exporter-otlp "
            "openinference-instrumentation-openai"
        )
        return False
    except Exception as e:
        logging.error(f"Failed to initialize Phoenix tracing: {e}")
        return False


def shutdown_tracing() -> None:
    """Shutdown the tracing provider gracefully."""
    global _tracing_initialized

    if not _tracing_initialized:
        return

    try:
        from opentelemetry import trace

        provider = trace.get_tracer_provider()
        if hasattr(provider, "shutdown"):
            provider.shutdown()
            logging.info("Phoenix tracing shutdown complete")
    except Exception as e:
        logging.error(f"Error shutting down tracing: {e}")
    finally:
        _tracing_initialized = False

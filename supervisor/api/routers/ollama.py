"""Ollama router for local model management."""

import logging
import os
from typing import Optional, List

import httpx
from fastapi import APIRouter
from pydantic import BaseModel

from ..settings import settings_store

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ollama", tags=["Ollama"])


# --- Models ---


class OllamaModel(BaseModel):
    """Information about an Ollama model."""

    name: str
    model: str
    modified_at: Optional[str] = None
    size: Optional[int] = None
    digest: Optional[str] = None
    # Model details (if available)
    parameter_size: Optional[str] = None
    quantization_level: Optional[str] = None
    family: Optional[str] = None


class OllamaStatus(BaseModel):
    """Ollama service status."""

    available: bool
    base_url: str
    models: List[OllamaModel] = []
    error: Optional[str] = None


# --- Endpoints ---


@router.get("/status", response_model=OllamaStatus)
async def get_ollama_status():
    """
    Check Ollama availability and list available models.

    Returns the status of the Ollama service and a list of locally
    available models that can be used with the ollama/ prefix.
    """
    settings = settings_store.load()
    base_url = (
        settings.api_keys.ollama_url
        or os.getenv("OLLAMA_BASE_URL")
        or "http://localhost:11434"
    )

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{base_url}/api/tags")
            response.raise_for_status()
            data = response.json()

            models = []
            for model_info in data.get("models", []):
                # Extract model details if available
                details = model_info.get("details", {})
                models.append(
                    OllamaModel(
                        name=model_info.get("name", ""),
                        model=f"ollama/{model_info.get('name', '')}",
                        modified_at=model_info.get("modified_at"),
                        size=model_info.get("size"),
                        digest=model_info.get("digest"),
                        parameter_size=details.get("parameter_size"),
                        quantization_level=details.get("quantization_level"),
                        family=details.get("family"),
                    )
                )

            return OllamaStatus(available=True, base_url=base_url, models=models)

    except httpx.ConnectError:
        return OllamaStatus(
            available=False,
            base_url=base_url,
            error="Cannot connect to Ollama service. Is Ollama running?",
        )
    except httpx.TimeoutException:
        return OllamaStatus(
            available=False,
            base_url=base_url,
            error="Timeout connecting to Ollama service.",
        )
    except Exception as e:
        return OllamaStatus(
            available=False, base_url=base_url, error=f"Error checking Ollama: {str(e)}"
        )


@router.get("/models")
async def list_ollama_models():
    """
    List available Ollama models.

    Returns a simplified list of model names that can be used
    with the supervisor or subagent model configuration.
    """
    status = await get_ollama_status()
    if not status.available:
        return {"models": [], "error": status.error}

    return {"models": [m.model for m in status.models]}

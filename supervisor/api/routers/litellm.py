"""LiteLLM router for unified model access."""

import logging
import os
from typing import Optional, Any

import httpx
from fastapi import APIRouter, Query
from pydantic import BaseModel

from ..settings import settings_store

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/litellm", tags=["LiteLLM"])


# --- Models ---


class LiteLLMModel(BaseModel):
    """Model information from LiteLLM."""

    id: str
    name: str
    provider: Optional[str] = None
    available: bool = True


class LiteLLMModelAlias(BaseModel):
    """Model alias configuration."""

    alias: str
    model_id: str
    provider: Optional[str] = None


class LiteLLMFallbackChain(BaseModel):
    """Fallback chain configuration."""

    models: list[str]


# --- Endpoints ---


@router.get("/models")
async def get_litellm_models():
    """
    Get available models from LiteLLM or configured providers.

    Attempts to fetch from LiteLLM if configured, otherwise returns
    a list of common models for configured API keys.
    """
    models: list[dict[str, Any]] = []
    settings = settings_store.load()

    # Try LiteLLM first
    litellm_url = settings.api_keys.litellm_base_url or os.getenv("LITELLM_BASE_URL")
    if litellm_url:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{litellm_url}/model/info")
                if response.status_code == 200:
                    data = response.json()
                    # LiteLLM returns model info in a specific format
                    if isinstance(data, dict) and "data" in data:
                        for model in data["data"]:
                            models.append(
                                {
                                    "id": model.get("id", model.get("model_name")),
                                    "name": model.get(
                                        "model_name", model.get("id", "Unknown")
                                    ),
                                    "provider": model.get("litellm_provider"),
                                    "available": True,
                                    "source": "litellm",
                                }
                            )
                        return {"models": models, "source": "litellm"}
        except Exception as e:
            logger.warning(f"Failed to fetch LiteLLM models: {e}")

    # Fall back to provider-specific models
    # OpenAI models
    if settings.api_keys.openai_key or os.getenv("OPENAI_API_KEY"):
        openai_models = [
            {"id": "gpt-4o", "name": "GPT-4o", "provider": "openai"},
            {"id": "gpt-4o-mini", "name": "GPT-4o Mini", "provider": "openai"},
            {"id": "gpt-4-turbo", "name": "GPT-4 Turbo", "provider": "openai"},
            {"id": "o1", "name": "o1", "provider": "openai"},
            {"id": "o1-mini", "name": "o1 Mini", "provider": "openai"},
            {"id": "o1-preview", "name": "o1 Preview", "provider": "openai"},
            {"id": "o4-mini", "name": "o4 Mini", "provider": "openai"},
        ]
        for m in openai_models:
            m["available"] = True
            m["source"] = "config"
        models.extend(openai_models)

    # OpenRouter models
    if settings.api_keys.openrouter_key or os.getenv("OPENROUTER_API_KEY"):
        openrouter_models = [
            {
                "id": "anthropic/claude-sonnet-4-20250514",
                "name": "Claude Sonnet 4",
                "provider": "openrouter/anthropic",
            },
            {
                "id": "anthropic/claude-3.5-sonnet",
                "name": "Claude 3.5 Sonnet",
                "provider": "openrouter/anthropic",
            },
            {
                "id": "anthropic/claude-3-opus",
                "name": "Claude 3 Opus",
                "provider": "openrouter/anthropic",
            },
            {
                "id": "openai/gpt-4o",
                "name": "GPT-4o (via OpenRouter)",
                "provider": "openrouter/openai",
            },
            {
                "id": "openai/o4-mini",
                "name": "o4 Mini (via OpenRouter)",
                "provider": "openrouter/openai",
            },
            {
                "id": "google/gemini-pro-1.5",
                "name": "Gemini Pro 1.5",
                "provider": "openrouter/google",
            },
            {
                "id": "meta-llama/llama-3.1-405b-instruct",
                "name": "Llama 3.1 405B",
                "provider": "openrouter/meta",
            },
        ]
        for m in openrouter_models:
            m["available"] = True
            m["source"] = "config"
        models.extend(openrouter_models)

    # Anthropic models (direct)
    if settings.api_keys.anthropic_key or os.getenv("ANTHROPIC_API_KEY"):
        anthropic_models = [
            {
                "id": "claude-sonnet-4-20250514",
                "name": "Claude Sonnet 4",
                "provider": "anthropic",
            },
            {
                "id": "claude-3-5-sonnet-20241022",
                "name": "Claude 3.5 Sonnet",
                "provider": "anthropic",
            },
            {
                "id": "claude-3-opus-20240229",
                "name": "Claude 3 Opus",
                "provider": "anthropic",
            },
            {
                "id": "claude-3-haiku-20240307",
                "name": "Claude 3 Haiku",
                "provider": "anthropic",
            },
        ]
        for m in anthropic_models:
            m["available"] = True
            m["source"] = "config"
        models.extend(anthropic_models)

    return {"models": models, "source": "config"}


@router.post("/test")
async def test_litellm_model(
    model_id: str = Query(..., description="Model ID to test"),
):
    """
    Test if a model is available and working.

    Makes a minimal API call to verify the model can be used.
    """
    # Try LiteLLM first
    litellm_url = os.getenv("LITELLM_BASE_URL")
    if litellm_url:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    f"{litellm_url}/chat/completions",
                    json={
                        "model": model_id,
                        "messages": [{"role": "user", "content": "test"}],
                        "max_tokens": 1,
                    },
                )
                if response.status_code == 200:
                    return {"valid": True, "model": model_id, "source": "litellm"}
                else:
                    return {
                        "valid": False,
                        "model": model_id,
                        "error": f"HTTP {response.status_code}",
                    }
        except Exception as e:
            return {"valid": False, "model": model_id, "error": str(e)}

    # Without LiteLLM, we can't easily test models
    return {
        "valid": None,
        "model": model_id,
        "message": "Cannot test without LiteLLM. Configure LITELLM_BASE_URL to enable.",
    }

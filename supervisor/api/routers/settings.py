"""Settings router for API key management and session defaults."""

import logging
from typing import Optional, Any, Dict

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ..settings import (
    ApiKeySettings,
    SessionDefaults,
    settings_store,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/settings", tags=["Settings"])


# --- Models ---


class SettingsResponse(BaseModel):
    """Response model for settings (masks sensitive values)."""

    api_keys: dict
    session_defaults: dict


class SettingsUpdate(BaseModel):
    """Request model for updating settings."""

    api_keys: Optional[ApiKeySettings] = None
    session_defaults: Optional[SessionDefaults] = None


class TestKeyRequest(BaseModel):
    """Request model for testing an API key."""

    provider: str
    api_key: str


# --- Helper Functions ---


def mask_api_key(key: Optional[str]) -> Optional[str]:
    """Mask an API key for display, showing only first 4 and last 4 chars."""
    if not key or len(key) < 12:
        return "****" if key else None
    return f"{key[:4]}...{key[-4:]}"


# --- Endpoints ---


@router.get("")
async def get_settings() -> SettingsResponse:
    """
    Get current application settings.

    API keys are masked for security - only first/last 4 characters shown.
    Use the has_key fields to check if a key is configured.
    """
    settings = settings_store.load()

    # Mask API keys in response
    api_keys_response = {
        "openai_key": mask_api_key(settings.api_keys.openai_key),
        "openrouter_key": mask_api_key(settings.api_keys.openrouter_key),
        "anthropic_key": mask_api_key(settings.api_keys.anthropic_key),
        "litellm_key": mask_api_key(settings.api_keys.litellm_key),
        "litellm_base_url": settings.api_keys.litellm_base_url,
        "sec_gemini_key": mask_api_key(settings.api_keys.sec_gemini_key),
        "sec_gemini_base_url": settings.api_keys.sec_gemini_base_url,
        "sec_gemini_websockets_url": settings.api_keys.sec_gemini_websockets_url,
        "sec_gemini_model": settings.api_keys.sec_gemini_model,
        "sec_gemini_enabled": settings.api_keys.sec_gemini_enabled,
        "ollama_url": settings.api_keys.ollama_url,
        # Boolean flags for UI to know if keys are configured
        "has_openai_key": bool(settings.api_keys.openai_key),
        "has_openrouter_key": bool(settings.api_keys.openrouter_key),
        "has_anthropic_key": bool(settings.api_keys.anthropic_key),
        "has_litellm_key": bool(settings.api_keys.litellm_key),
        "has_sec_gemini_key": bool(settings.api_keys.sec_gemini_key),
    }

    return SettingsResponse(
        api_keys=api_keys_response,
        session_defaults=settings.session_defaults.model_dump(),
    )


@router.post("")
async def update_settings(data: SettingsUpdate) -> SettingsResponse:
    """
    Update application settings.

    Partial updates are supported - only provided fields are updated.
    API keys are encrypted at rest.
    """
    settings = settings_store.load()

    if data.api_keys:
        # Merge with existing, only updating non-None values
        current = settings.api_keys.model_dump()
        updates = data.api_keys.model_dump(exclude_unset=True)
        for key, value in updates.items():
            if value is not None:
                current[key] = value
            elif key not in settings_store.SENSITIVE_FIELDS:
                current[key] = None
        settings.api_keys = ApiKeySettings.model_validate(current)

    if data.session_defaults:
        # Merge with existing
        current = settings.session_defaults.model_dump()
        updates = data.session_defaults.model_dump(exclude_unset=True)
        for key, value in updates.items():
            if value is not None:
                current[key] = value
        settings.session_defaults = SessionDefaults.model_validate(current)

    settings_store.save(settings)

    # Return masked response
    return await get_settings()


@router.delete("/api-keys/{provider}")
async def delete_api_key(provider: str):
    """
    Delete a specific API key.

    Valid providers: openai, openrouter, anthropic, sec_gemini
    """
    valid_providers = ["openai", "openrouter", "anthropic", "litellm", "sec_gemini"]
    if provider.lower() not in valid_providers:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid provider. Must be one of: {valid_providers}",
        )

    settings = settings_store.load()
    key_field = f"{provider.lower()}_key"

    if hasattr(settings.api_keys, key_field):
        setattr(settings.api_keys, key_field, None)
        settings_store.save(settings)

    return {"status": "deleted", "provider": provider}


@router.post("/test-key")
async def test_api_key(data: TestKeyRequest):
    """
    Test if an API key is valid by making a minimal API call.

    Supported providers: openai, openrouter, anthropic
    """
    provider = data.provider.lower()
    api_key = data.api_key

    if not api_key or not api_key.strip():
        raise HTTPException(status_code=400, detail="API key is required")

    test_configs: Dict[str, Dict[str, Any]] = {
        "openai": {
            "url": "https://api.openai.com/v1/models",
            "headers": {"Authorization": f"Bearer {api_key}"},
        },
        "openrouter": {
            "url": "https://openrouter.ai/api/v1/models",
            "headers": {"Authorization": f"Bearer {api_key}"},
        },
        "anthropic": {
            "url": "https://api.anthropic.com/v1/messages",
            "headers": {
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            # Anthropic requires a POST with minimal body to validate
            "method": "POST",
            "json": {
                "model": "claude-3-haiku-20240307",
                "max_tokens": 1,
                "messages": [{"role": "user", "content": "test"}],
            },
        },
    }

    if provider not in test_configs:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported provider: {provider}. Supported: {list(test_configs.keys())}",
        )

    config = test_configs[provider]

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            method = config.get("method", "GET")
            if method == "POST":
                response = await client.post(
                    config["url"],
                    headers=config["headers"],
                    json=config.get("json"),
                )
            else:
                response = await client.get(config["url"], headers=config["headers"])

            # Check for auth errors
            if response.status_code == 401:
                return {
                    "valid": False,
                    "error": "Invalid API key",
                    "status_code": 401,
                }
            elif response.status_code == 403:
                return {
                    "valid": False,
                    "error": "Access forbidden - check API key permissions",
                    "status_code": 403,
                }
            elif response.status_code >= 400:
                return {
                    "valid": False,
                    "error": f"API error: {response.status_code}",
                    "status_code": response.status_code,
                }

            return {"valid": True, "provider": provider}

    except httpx.TimeoutException:
        return {"valid": False, "error": "Connection timeout"}
    except httpx.ConnectError:
        return {"valid": False, "error": "Failed to connect to API"}
    except Exception as e:
        # Log only exception type, not the full error which may contain sensitive data
        logger.error(f"Error testing API key for {provider}: {type(e).__name__}")
        return {"valid": False, "error": "An error occurred while testing the API key"}

#!/usr/bin/env python3
"""LLM client configuration utilities.

This module provides centralized configuration for LLM API clients,
supporting routing through LiteLLM when available.
"""

import logging
import os
from typing import Optional, Tuple

from openai import AsyncOpenAI

logger = logging.getLogger(__name__)


def _key_is_from_environment() -> bool:
    """Check if API key is available from environment variables."""
    return bool(os.getenv("OPENROUTER_API_KEY") or os.getenv("OPENAI_API_KEY"))


def _normalize_provider(provider: Optional[str]) -> Optional[str]:
    if not provider:
        return None
    normalized = provider.strip().lower()
    return normalized or None


def _provider_base_url(provider: str) -> Optional[str]:
    if provider == "litellm":
        return os.getenv("LITELLM_BASE_URL") or "http://localhost:4000"
    if provider == "ollama":
        return os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    if provider == "openrouter":
        return "https://openrouter.ai/api/v1"
    if provider == "openai":
        return "https://api.openai.com/v1"
    return None


def get_llm_base_url(
    use_openrouter: bool = False,
    explicit_api_key: Optional[str] = None,
    provider: Optional[str] = None,
    base_url_override: Optional[str] = None,
) -> str:
    """
    Get the appropriate base URL for LLM API calls.

    Priority:
    1. LITELLM_BASE_URL - but only if API keys are in environment
       (LiteLLM can only use keys from its own environment, not forwarded keys)
    2. OpenRouter URL if use_openrouter is True
    3. OpenAI direct URL as fallback

    Args:
        use_openrouter: Whether to prefer OpenRouter when LiteLLM is not configured.
        explicit_api_key: If set, indicates a user-provided key that bypasses LiteLLM.

    Returns:
        The base URL to use for LLM API calls.
    """
    if base_url_override:
        return base_url_override

    normalized_provider = _normalize_provider(provider)
    if normalized_provider:
        provider_url = _provider_base_url(normalized_provider)
        if provider_url:
            return provider_url

    litellm_url = os.getenv("LITELLM_BASE_URL")

    # Use LiteLLM only when:
    # 1. LITELLM_BASE_URL is configured
    # 2. API keys are available in the environment (not just from dashboard)
    # 3. No explicit user-provided key is being used
    if litellm_url and _key_is_from_environment() and not explicit_api_key:
        logger.debug(f"Using LiteLLM gateway at {litellm_url}")
        return litellm_url

    # Log why we're bypassing LiteLLM
    if litellm_url and explicit_api_key:
        logger.debug("Bypassing LiteLLM: user-provided API key (direct to provider)")
    elif litellm_url and not _key_is_from_environment():
        logger.debug(
            "Bypassing LiteLLM: no API keys in environment (direct to provider)"
        )

    if use_openrouter:
        return "https://openrouter.ai/api/v1"

    return "https://api.openai.com/v1"


def is_using_litellm(
    explicit_api_key: Optional[str] = None, provider: Optional[str] = None
) -> bool:
    """Check if LiteLLM gateway will be used for requests."""
    if _normalize_provider(provider) == "litellm":
        return True
    litellm_url = os.getenv("LITELLM_BASE_URL")
    return bool(litellm_url and _key_is_from_environment() and not explicit_api_key)


def get_api_key(api_key: Optional[str] = None) -> Optional[str]:
    """
    Get the API key for LLM calls.

    When using LiteLLM with forward_client_api_key enabled, the actual API key
    must be passed through so LiteLLM can forward it to the provider.

    Args:
        api_key: Explicitly provided API key (takes precedence).

    Returns:
        The API key to use.
    """
    # Explicit API key always takes precedence
    if api_key:
        return api_key

    # Fall back to environment variables
    return os.getenv("OPENROUTER_API_KEY") or os.getenv("OPENAI_API_KEY")


def should_use_openrouter(
    use_openrouter: Optional[bool] = None,
    api_key: Optional[str] = None,
    provider: Optional[str] = None,
) -> bool:
    """
    Determine if OpenRouter-style API calls should be used.

    When LiteLLM is configured (with env keys), we use OpenRouter-style parameters
    (max_tokens, temperature) since LiteLLM normalizes these.

    Args:
        use_openrouter: Explicit preference for OpenRouter.
        api_key: API key (used to auto-detect OpenRouter keys).

    Returns:
        True if OpenRouter-style parameters should be used.
    """
    normalized_provider = _normalize_provider(provider)
    if normalized_provider in {"openrouter", "litellm", "ollama"}:
        return True
    if normalized_provider == "openai":
        return False

    # When using LiteLLM with env keys, use OpenRouter-style params
    if is_using_litellm(explicit_api_key=api_key):
        return True

    if use_openrouter is not None:
        return use_openrouter

    # Auto-detect based on API key
    if api_key:
        return api_key.startswith("sk-or-") or "openrouter" in api_key.lower()

    return bool(os.getenv("OPENROUTER_API_KEY"))


def create_llm_client(
    api_key: Optional[str] = None,
    use_openrouter: Optional[bool] = None,
    provider: Optional[str] = None,
    base_url_override: Optional[str] = None,
) -> Tuple[AsyncOpenAI, bool]:
    """
    Create an AsyncOpenAI client with proper configuration.

    Args:
        api_key: Explicit API key to use. If provided, bypasses LiteLLM.
        use_openrouter: Whether to use OpenRouter-style parameters.

    Returns:
        Tuple of (AsyncOpenAI client, use_openrouter flag for parameter selection).
    """
    resolved_key = get_api_key(api_key)
    use_or = should_use_openrouter(use_openrouter, resolved_key, provider=provider)

    # Pass the explicit key to determine if we should bypass LiteLLM
    base_url = get_llm_base_url(
        use_or,
        explicit_api_key=api_key,
        provider=provider,
        base_url_override=base_url_override,
    )

    client = AsyncOpenAI(base_url=base_url, api_key=resolved_key)

    normalized_provider = _normalize_provider(provider)
    if is_using_litellm(explicit_api_key=api_key, provider=provider):
        logger.info(f"Created LLM client using LiteLLM gateway at {base_url}")
    else:
        provider_label = "OpenRouter" if use_or else "OpenAI"
        if normalized_provider:
            provider_label = normalized_provider
        logger.info(f"Created LLM client using {provider_label} at {base_url}")

    return client, use_or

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


def get_llm_base_url(use_openrouter: bool = False) -> str:
    """
    Get the appropriate base URL for LLM API calls.

    Priority:
    1. LITELLM_BASE_URL environment variable (if set, routes through LiteLLM)
    2. OpenRouter URL if use_openrouter is True
    3. OpenAI direct URL as fallback

    Args:
        use_openrouter: Whether to prefer OpenRouter when LiteLLM is not configured.

    Returns:
        The base URL to use for LLM API calls.
    """
    litellm_url = os.getenv("LITELLM_BASE_URL")
    if litellm_url:
        logger.debug(f"Using LiteLLM gateway at {litellm_url}")
        return litellm_url

    if use_openrouter:
        return "https://openrouter.ai/api/v1"

    return "https://api.openai.com/v1"


def is_using_litellm() -> bool:
    """Check if LiteLLM gateway is configured."""
    return bool(os.getenv("LITELLM_BASE_URL"))


def get_api_key(api_key: Optional[str] = None) -> Optional[str]:
    """
    Get the API key for LLM calls.

    When using LiteLLM, the API key can be any value (LiteLLM handles auth).
    Otherwise, prefer OPENROUTER_API_KEY, then OPENAI_API_KEY.

    Args:
        api_key: Explicitly provided API key (takes precedence).

    Returns:
        The API key to use.
    """
    if api_key:
        return api_key

    # When using LiteLLM, we can use any API key as LiteLLM handles auth internally
    if is_using_litellm():
        # Return any available key, or a placeholder
        return (
            os.getenv("OPENROUTER_API_KEY")
            or os.getenv("OPENAI_API_KEY")
            or "litellm-internal"
        )

    return os.getenv("OPENROUTER_API_KEY") or os.getenv("OPENAI_API_KEY")


def should_use_openrouter(
    use_openrouter: Optional[bool] = None, api_key: Optional[str] = None
) -> bool:
    """
    Determine if OpenRouter-style API calls should be used.

    When LiteLLM is configured, we always use OpenRouter-style parameters
    (max_tokens, temperature) since LiteLLM normalizes these.

    Args:
        use_openrouter: Explicit preference for OpenRouter.
        api_key: API key (used to auto-detect OpenRouter keys).

    Returns:
        True if OpenRouter-style parameters should be used.
    """
    # When using LiteLLM, always use OpenRouter-style params (max_tokens, temperature)
    if is_using_litellm():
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
) -> Tuple[AsyncOpenAI, bool]:
    """
    Create an AsyncOpenAI client with proper configuration.

    Args:
        api_key: Explicit API key to use.
        use_openrouter: Whether to use OpenRouter-style parameters.

    Returns:
        Tuple of (AsyncOpenAI client, use_openrouter flag for parameter selection).
    """
    resolved_key = get_api_key(api_key)
    use_or = should_use_openrouter(use_openrouter, resolved_key)
    base_url = get_llm_base_url(use_or)

    client = AsyncOpenAI(base_url=base_url, api_key=resolved_key)

    if is_using_litellm():
        logger.info(f"Created LLM client using LiteLLM gateway at {base_url}")
    else:
        provider = "OpenRouter" if use_or else "OpenAI"
        logger.debug(f"Created LLM client using {provider} at {base_url}")

    return client, use_or

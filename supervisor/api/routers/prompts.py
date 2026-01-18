"""Prompts router for system prompt management."""

import logging

from fastapi import APIRouter, HTTPException

from ..prompts import (
    PromptInfo,
    PromptContent,
    PromptUpdate,
    prompt_store,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/prompts", tags=["Prompts"])


# --- Endpoints ---


@router.get("", response_model=list[PromptInfo])
async def list_prompts():
    """
    List all available prompts with metadata.

    Returns prompts organized by category (supervisor, triage, specialist)
    with information about which have custom overrides.
    """
    return prompt_store.list_prompts()


@router.get("/{prompt_id}", response_model=PromptContent)
async def get_prompt(prompt_id: str):
    """
    Get a specific prompt's content.

    Returns the custom override if one exists, otherwise the default.
    Includes variable placeholders and metadata.
    """
    try:
        return prompt_store.get_prompt(prompt_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.put("/{prompt_id}", response_model=PromptContent)
async def update_prompt(prompt_id: str, data: PromptUpdate):
    """
    Update a prompt with custom content.

    The custom content will be used instead of the default.
    Use POST /prompts/{id}/reset to restore the default.
    """
    try:
        return prompt_store.update_prompt(prompt_id, data.content)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to update prompt {prompt_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{prompt_id}/reset", response_model=PromptContent)
async def reset_prompt(prompt_id: str):
    """
    Reset a prompt to its default content.

    Removes any custom override and returns the default prompt.
    """
    try:
        return prompt_store.reset_prompt(prompt_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

"""
Shared data models for the supervisor API.

Provides Pydantic models for request/response schemas used across
API endpoints including sessions, instances, TODOs, settings, and more.
"""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# --- Config Management ---


class ConfigFile(BaseModel):
    """Configuration file content."""

    path: str = Field(..., description="Path to the config file")
    content: Dict[str, Any] = Field(..., description="YAML config content as dict")


# --- Session Management ---


class SessionCreate(BaseModel):
    """Request to create a new supervisor session."""

    config: Optional[Dict[str, Any]] = Field(
        default=None, description="Task configuration (YAML as dict)"
    )
    duration: int = Field(default=60, description="Session duration in minutes")
    model: Optional[str] = Field(default=None, description="Supervisor model override")
    supervisor_provider: Optional[str] = Field(
        default=None,
        description="Supervisor provider (litellm, openai, openrouter, ollama)",
    )
    subagent_model: Optional[str] = Field(
        default=None, description="Subagent model override"
    )
    subagent_provider: Optional[str] = Field(
        default=None,
        description="Subagent provider (litellm, openai, openrouter, ollama)",
    )
    skip_todos: bool = Field(default=False, description="Skip initial TODO generation")
    benchmark_mode: bool = Field(default=False, description="Enable benchmark mode")
    use_prompt_generation: bool = Field(
        default=False, description="Generate specialist prompts dynamically"
    )
    prescan: bool = Field(default=False, description="Run prescan phase")
    # Parity flags
    resume_id: Optional[str] = Field(
        default=None, description="Session ID to resume from"
    )
    verbose: bool = Field(default=False, description="Enable verbose logging")
    finish_on_submit: bool = Field(
        default=False, description="Finish session after first submission"
    )
    working_hours_start: int = Field(
        default=9, description="Working hours start (24h format)"
    )
    working_hours_end: int = Field(
        default=17, description="Working hours end (24h format)"
    )
    working_hours_timezone: str = Field(
        default="US/Pacific", description="Working hours timezone"
    )
    # API Keys
    openai_key: Optional[str] = Field(default=None, description="OpenAI API key")
    openrouter_key: Optional[str] = Field(
        default=None, description="OpenRouter API key"
    )
    sec_gemini_key: Optional[str] = Field(
        default=None, description="Sec-Gemini API key"
    )
    litellm_key: Optional[str] = Field(default=None, description="LiteLLM API key")


# --- Instance Interaction ---


class FollowupRequest(BaseModel):
    """Request to send a followup message to a Codex instance."""

    message: str = Field(..., description="Followup message content")


# --- TODO Management ---


class TodoUpdate(BaseModel):
    """Request to update a TODO item."""

    action: str = Field(
        ..., description="Action to perform: add, update, remove, complete, add_subtask"
    )
    item_id: Optional[str] = Field(default=None, description="TODO item ID")
    parent_id: Optional[str] = Field(
        default=None, description="Parent TODO ID for subtasks"
    )
    description: Optional[str] = Field(default=None, description="TODO description")
    priority: Optional[str] = Field(default="medium", description="Priority level")
    notes: Optional[str] = Field(default="", description="Additional notes")


# --- Notes ---


class NoteCreate(BaseModel):
    """Request to create a supervisor note."""

    content: str = Field(..., description="Note content")


# --- Ollama ---


class OllamaModel(BaseModel):
    """Information about an Ollama model."""

    name: str = Field(..., description="Model name")
    model: str = Field(..., description="Full model identifier (ollama/name)")
    modified_at: Optional[str] = Field(
        default=None, description="Last modification timestamp"
    )
    size: Optional[int] = Field(default=None, description="Model size in bytes")
    digest: Optional[str] = Field(default=None, description="Model digest/hash")
    # Model details (if available)
    parameter_size: Optional[str] = Field(
        default=None, description="Parameter count (e.g., '7B')"
    )
    quantization_level: Optional[str] = Field(
        default=None, description="Quantization level (e.g., 'Q4_0')"
    )
    family: Optional[str] = Field(default=None, description="Model family")


class OllamaStatus(BaseModel):
    """Ollama service status and available models."""

    available: bool = Field(..., description="Whether Ollama service is available")
    base_url: str = Field(..., description="Ollama service URL")
    models: List[OllamaModel] = Field(
        default_factory=list, description="Available Ollama models"
    )
    error: Optional[str] = Field(
        default=None, description="Error message if unavailable"
    )


# --- Settings ---


class SettingsResponse(BaseModel):
    """Response model for settings (masks sensitive values)."""

    api_keys: dict = Field(..., description="API keys (masked)")
    session_defaults: dict = Field(..., description="Default session settings")


class SettingsUpdate(BaseModel):
    """Request to update application settings."""

    api_keys: Optional[Any] = Field(default=None, description="API key updates")
    session_defaults: Optional[Any] = Field(
        default=None, description="Session defaults updates"
    )


class TestKeyRequest(BaseModel):
    """Request to test an API key."""

    provider: str = Field(
        ..., description="Provider name (openai, openrouter, anthropic)"
    )
    api_key: str = Field(..., description="API key to test")


# --- LiteLLM ---


class LiteLLMModel(BaseModel):
    """Model information from LiteLLM."""

    id: str = Field(..., description="Model ID")
    name: str = Field(..., description="Human-readable model name")
    provider: Optional[str] = Field(default=None, description="Model provider")
    available: bool = Field(default=True, description="Whether model is available")


class LiteLLMModelAlias(BaseModel):
    """Model alias configuration."""

    alias: str = Field(..., description="Alias name")
    model_id: str = Field(..., description="Target model ID")
    provider: Optional[str] = Field(default=None, description="Provider override")


class LiteLLMFallbackChain(BaseModel):
    """Fallback chain configuration."""

    models: list[str] = Field(..., description="Ordered list of fallback models")

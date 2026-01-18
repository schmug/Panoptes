"""
Backend settings storage for API keys and configuration.

Provides encrypted storage for sensitive values like API keys,
with file-based persistence for Docker environments.

Security Notes:
- API keys are encrypted at rest using Fernet symmetric encryption
- On Unix systems, key and settings files have restricted permissions (0o600)
- On Windows, file permissions are not enforced; ensure the settings directory
  has appropriate ACLs configured manually for production use
"""

import json
import logging
import os
import shutil
import tempfile
from pathlib import Path
from typing import Any, Optional

from cryptography.fernet import Fernet
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class ApiKeySettings(BaseModel):
    """API key configuration for LLM providers."""

    openai_key: Optional[str] = Field(default=None, description="OpenAI API key")
    openrouter_key: Optional[str] = Field(
        default=None, description="OpenRouter API key"
    )
    anthropic_key: Optional[str] = Field(default=None, description="Anthropic API key")
    litellm_key: Optional[str] = Field(default=None, description="LiteLLM API key")
    litellm_base_url: Optional[str] = Field(
        default=None, description="LiteLLM gateway base URL"
    )
    sec_gemini_key: Optional[str] = Field(
        default=None, description="Sec-Gemini API key"
    )
    sec_gemini_base_url: Optional[str] = Field(
        default=None, description="Sec-Gemini API base URL"
    )
    sec_gemini_websockets_url: Optional[str] = Field(
        default=None, description="Sec-Gemini websockets URL"
    )
    sec_gemini_model: Optional[str] = Field(
        default=None, description="Sec-Gemini default model"
    )
    sec_gemini_enabled: Optional[bool] = Field(
        default=None, description="Enable Sec-Gemini sessions"
    )
    ollama_url: Optional[str] = Field(
        default="http://localhost:11434", description="Ollama server URL"
    )


class SessionDefaults(BaseModel):
    """Default settings for new sessions."""

    duration: int = Field(default=60, ge=5, le=1440, description="Duration in minutes")
    supervisor_provider: Optional[str] = Field(
        default=None,
        description="Default supervisor provider (litellm, openai, openrouter, ollama)",
    )
    supervisor_model: Optional[str] = Field(
        default=None, description="Default supervisor model"
    )
    subagent_provider: Optional[str] = Field(
        default=None,
        description="Default subagent provider (litellm, openai, openrouter, ollama)",
    )
    subagent_model: Optional[str] = Field(
        default=None, description="Default subagent model"
    )
    summarization_model: Optional[str] = Field(
        default=None, description="Model for context summarization"
    )
    router_model: Optional[str] = Field(
        default=None, description="Model for task routing"
    )
    benchmark_mode: bool = Field(default=False, description="Enable benchmark mode")
    skip_todos: bool = Field(default=False, description="Skip initial TODO generation")
    working_hours_start: int = Field(
        default=9, ge=0, le=23, description="Working hours start (24h)"
    )
    working_hours_end: int = Field(
        default=17, ge=0, le=23, description="Working hours end (24h)"
    )
    working_hours_timezone: str = Field(
        default="US/Pacific", description="Working hours timezone"
    )


class Settings(BaseModel):
    """Complete application settings."""

    api_keys: ApiKeySettings = Field(default_factory=ApiKeySettings)
    session_defaults: SessionDefaults = Field(default_factory=SessionDefaults)


class SettingsStore:
    """
    Encrypted file-based settings storage.

    API keys are encrypted at rest using Fernet symmetric encryption.
    The encryption key is derived from an environment variable or generated
    and stored in the settings directory.
    """

    SENSITIVE_FIELDS = {
        "openai_key",
        "openrouter_key",
        "anthropic_key",
        "litellm_key",
        "sec_gemini_key",
    }

    def __init__(self, settings_dir: Optional[Path] = None):
        """
        Initialize the settings store.

        Args:
            settings_dir: Directory for settings storage. Defaults to ./settings
        """
        self.settings_dir = settings_dir or Path("./settings")
        self.settings_dir.mkdir(parents=True, exist_ok=True)
        self.settings_file = self.settings_dir / "settings.json"
        self.key_file = self.settings_dir / ".encryption_key"

        self._fernet: Optional[Fernet] = None

    def _get_fernet(self) -> Fernet:
        """Get or create the Fernet encryption instance."""
        if self._fernet is not None:
            return self._fernet

        # Try environment variable first
        env_key = os.environ.get("SETTINGS_ENCRYPTION_KEY")
        if env_key:
            try:
                self._fernet = Fernet(env_key.encode())
                return self._fernet
            except (ValueError, TypeError):
                logger.warning("Invalid SETTINGS_ENCRYPTION_KEY, generating new key")

        # Try to load from key file
        if self.key_file.exists():
            try:
                key = self.key_file.read_bytes()
                self._fernet = Fernet(key)
                return self._fernet
            except (OSError, ValueError, TypeError):
                logger.warning("Invalid key file, generating new key")

        # Generate new key
        key = Fernet.generate_key()
        self.key_file.write_bytes(key)
        # Restrict permissions on key file (Unix only)
        try:
            os.chmod(self.key_file, 0o600)
        except OSError:
            # Windows doesn't support chmod - log warning for production awareness
            logger.warning(
                "Could not set restrictive permissions on encryption key file. "
                "On Windows, ensure the settings directory has appropriate ACLs "
                "to protect sensitive data."
            )
        self._fernet = Fernet(key)
        logger.info("Generated new encryption key for settings")
        return self._fernet

    def _encrypt_value(self, value: str) -> str:
        """Encrypt a string value."""
        if not value:
            return ""
        fernet = self._get_fernet()
        encrypted = fernet.encrypt(value.encode())
        return encrypted.decode()

    def _decrypt_value(self, encrypted: str) -> str:
        """Decrypt an encrypted string value."""
        if not encrypted:
            return ""
        try:
            fernet = self._get_fernet()
            decrypted = fernet.decrypt(encrypted.encode())
            return decrypted.decode()
        except (ValueError, TypeError, AttributeError) as e:
            logger.error(f"Failed to decrypt value: {e}")
            return ""

    def _encrypt_sensitive_data(self, data: dict[str, Any]) -> dict[str, Any]:
        """Encrypt sensitive fields in a dictionary."""
        result = data.copy()
        if "api_keys" in result:
            api_keys = result["api_keys"].copy()
            for field in self.SENSITIVE_FIELDS:
                if field in api_keys and api_keys[field]:
                    api_keys[field] = self._encrypt_value(api_keys[field])
            result["api_keys"] = api_keys
        return result

    def _decrypt_sensitive_data(self, data: dict[str, Any]) -> dict[str, Any]:
        """Decrypt sensitive fields in a dictionary."""
        result = data.copy()
        if "api_keys" in result:
            api_keys = result["api_keys"].copy()
            for field in self.SENSITIVE_FIELDS:
                if field in api_keys and api_keys[field]:
                    api_keys[field] = self._decrypt_value(api_keys[field])
            result["api_keys"] = api_keys
        return result

    def load(self) -> Settings:
        """Load settings from disk, decrypting sensitive values."""
        if not self.settings_file.exists():
            return Settings()

        try:
            with open(self.settings_file, "r") as f:
                encrypted_data = json.load(f)
            decrypted_data = self._decrypt_sensitive_data(encrypted_data)
            return Settings.model_validate(decrypted_data)
        except (OSError, json.JSONDecodeError, ValueError) as e:
            logger.error(f"Failed to load settings: {e}")
            return Settings()

    def save(self, settings: Settings) -> None:
        """
        Save settings to disk, encrypting sensitive values.

        Uses atomic write (write to temp file, then rename) to prevent
        data corruption from concurrent writes or crashes.
        """
        data = settings.model_dump()
        encrypted_data = self._encrypt_sensitive_data(data)

        # Use atomic write: write to temp file, then move
        fd = None
        tmp_path = None
        try:
            fd, tmp_path = tempfile.mkstemp(
                dir=str(self.settings_dir),
                prefix=".settings_",
                suffix=".tmp",
            )
            with os.fdopen(fd, "w") as f:
                fd = None  # Prevent double-close
                json.dump(encrypted_data, f, indent=2)

            # Atomic move (same filesystem, so rename is atomic)
            shutil.move(tmp_path, self.settings_file)
            tmp_path = None  # Prevent cleanup on success

            # Restrict permissions on settings file (Unix only)
            try:
                os.chmod(self.settings_file, 0o600)
            except OSError:
                pass

            logger.info("Settings saved successfully")
        except OSError as e:
            logger.error(f"Failed to save settings: {e}")
            raise
        finally:
            # Clean up temp file on error
            if fd is not None:
                try:
                    os.close(fd)
                except OSError:
                    pass
            if tmp_path is not None:
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass

    def update_api_keys(self, api_keys: ApiKeySettings) -> Settings:
        """Update only the API keys section."""
        settings = self.load()
        # Merge: only update fields that are provided (not None)
        current_keys = settings.api_keys.model_dump()
        new_keys = api_keys.model_dump(exclude_unset=True)
        for key, value in new_keys.items():
            if value is not None:
                current_keys[key] = value
        settings.api_keys = ApiKeySettings.model_validate(current_keys)
        self.save(settings)
        return settings

    def get_api_key(self, provider: str) -> Optional[str]:
        """Get a specific API key by provider name."""
        settings = self.load()
        key_map = {
            "openai": settings.api_keys.openai_key,
            "openrouter": settings.api_keys.openrouter_key,
            "anthropic": settings.api_keys.anthropic_key,
            "litellm": settings.api_keys.litellm_key,
            "sec_gemini": settings.api_keys.sec_gemini_key,
        }
        return key_map.get(provider.lower())

    def get_effective_api_key(
        self, openai_key: Optional[str] = None, openrouter_key: Optional[str] = None
    ) -> tuple[Optional[str], bool]:
        """
        Get the effective API key to use, with priority:
        1. Explicitly provided keys (from session start request)
        2. Stored settings
        3. Environment variables

        Returns:
            Tuple of (api_key, use_openrouter)
        """
        # Check explicit keys first
        if openrouter_key and openrouter_key.strip():
            return openrouter_key.strip(), True
        if openai_key and openai_key.strip():
            return openai_key.strip(), False

        # Check stored settings
        settings = self.load()
        if settings.api_keys.openrouter_key:
            return settings.api_keys.openrouter_key, True
        if settings.api_keys.openai_key:
            return settings.api_keys.openai_key, False

        # Fall back to environment variables
        env_openrouter = os.getenv("OPENROUTER_API_KEY")
        if env_openrouter and env_openrouter.strip():
            return env_openrouter.strip(), True
        env_openai = os.getenv("OPENAI_API_KEY")
        if env_openai and env_openai.strip():
            return env_openai.strip(), False

        return None, False


# Global settings store instance
settings_store = SettingsStore()

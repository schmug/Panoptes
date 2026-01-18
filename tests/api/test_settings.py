"""
API tests for settings endpoints.

These tests verify CRUD operations on application settings,
including encrypted API key storage.
"""

import pytest


@pytest.fixture
def settings_store_fixture(tmp_path, monkeypatch):
    """Create an isolated settings store for testing."""
    from supervisor.api.settings import SettingsStore

    # Create fresh settings store with temp directory
    store = SettingsStore(settings_dir=tmp_path / "settings")

    # Patch the global settings_store used by the API
    monkeypatch.setattr("supervisor.api.routers.settings.settings_store", store)
    monkeypatch.setattr("supervisor.api.settings.settings_store", store)

    return store


class TestGetSettings:
    """Tests for GET /settings endpoint."""

    def test_get_settings_returns_structure(self, api_client, settings_store_fixture):
        """Test that getting settings returns expected structure."""
        response = api_client.get("/settings")

        assert response.status_code == 200
        data = response.json()
        assert "api_keys" in data
        assert "session_defaults" in data

    def test_get_settings_masks_api_keys(self, api_client, settings_store_fixture):
        """Test that API keys are masked in response."""
        from supervisor.api.settings import Settings, ApiKeySettings

        # Save a test API key
        settings = Settings(
            api_keys=ApiKeySettings(openai_key="sk-test-key-12345678901234567890")
        )
        settings_store_fixture.save(settings)

        response = api_client.get("/settings")

        assert response.status_code == 200
        data = response.json()

        # Key should be masked
        assert data["api_keys"]["openai_key"] == "sk-t...7890"
        assert data["api_keys"]["has_openai_key"] is True

    def test_get_settings_empty_returns_defaults(
        self, api_client, settings_store_fixture
    ):
        """Test that empty settings returns default values."""
        response = api_client.get("/settings")

        assert response.status_code == 200
        data = response.json()

        # Check defaults
        assert data["session_defaults"]["duration"] == 60
        assert data["session_defaults"]["working_hours_start"] == 9
        assert data["session_defaults"]["working_hours_end"] == 17
        assert data["api_keys"]["has_openai_key"] is False
        assert data["api_keys"]["has_openrouter_key"] is False


class TestUpdateSettings:
    """Tests for POST /settings endpoint."""

    def test_update_api_keys(self, api_client, settings_store_fixture):
        """Test updating API keys."""
        response = api_client.post(
            "/settings",
            json={
                "api_keys": {
                    "openai_key": "sk-new-key-12345678901234567890",
                    "openrouter_key": "sk-or-new-key-12345678901234567890",
                }
            },
        )

        assert response.status_code == 200
        data = response.json()

        assert data["api_keys"]["has_openai_key"] is True
        assert data["api_keys"]["has_openrouter_key"] is True

    def test_update_session_defaults(self, api_client, settings_store_fixture):
        """Test updating session defaults."""
        response = api_client.post(
            "/settings",
            json={
                "session_defaults": {
                    "duration": 120,
                    "benchmark_mode": True,
                    "working_hours_start": 10,
                }
            },
        )

        assert response.status_code == 200
        data = response.json()

        assert data["session_defaults"]["duration"] == 120
        assert data["session_defaults"]["benchmark_mode"] is True
        assert data["session_defaults"]["working_hours_start"] == 10
        # Other defaults should remain unchanged
        assert data["session_defaults"]["working_hours_end"] == 17

    def test_partial_update_preserves_existing(
        self, api_client, settings_store_fixture
    ):
        """Test that partial updates preserve existing values."""
        # First update
        api_client.post(
            "/settings",
            json={"api_keys": {"openai_key": "sk-first-key-12345678901234567890"}},
        )

        # Second update with different key
        response = api_client.post(
            "/settings",
            json={
                "api_keys": {"openrouter_key": "sk-or-second-key-12345678901234567890"}
            },
        )

        assert response.status_code == 200
        data = response.json()

        # Both keys should be present
        assert data["api_keys"]["has_openai_key"] is True
        assert data["api_keys"]["has_openrouter_key"] is True


class TestDeleteApiKey:
    """Tests for DELETE /settings/api-keys/{provider} endpoint."""

    def test_delete_api_key(self, api_client, settings_store_fixture):
        """Test deleting a specific API key."""
        # First add a key
        api_client.post(
            "/settings",
            json={"api_keys": {"openai_key": "sk-test-key-12345678901234567890"}},
        )

        # Delete it
        response = api_client.delete("/settings/api-keys/openai")

        assert response.status_code == 200
        assert response.json()["status"] == "deleted"

        # Verify it's gone
        get_response = api_client.get("/settings")
        assert get_response.json()["api_keys"]["has_openai_key"] is False

    def test_delete_invalid_provider(self, api_client, settings_store_fixture):
        """Test deleting with invalid provider returns 400."""
        response = api_client.delete("/settings/api-keys/invalid_provider")

        assert response.status_code == 400
        assert "Invalid provider" in response.json()["detail"]


class TestTestApiKey:
    """Tests for POST /settings/test-key endpoint."""

    def test_test_key_requires_provider(self, api_client, settings_store_fixture):
        """Test that provider is required."""
        response = api_client.post(
            "/settings/test-key", json={"provider": "", "api_key": "sk-test"}
        )

        # Should return validation error or bad request
        assert response.status_code in [400, 422]

    def test_test_key_requires_api_key(self, api_client, settings_store_fixture):
        """Test that api_key is required."""
        response = api_client.post(
            "/settings/test-key", json={"provider": "openai", "api_key": ""}
        )

        assert response.status_code == 400
        assert "required" in response.json()["detail"].lower()

    def test_test_key_unsupported_provider(self, api_client, settings_store_fixture):
        """Test that unsupported provider returns error."""
        response = api_client.post(
            "/settings/test-key", json={"provider": "unsupported", "api_key": "sk-test"}
        )

        assert response.status_code == 400
        assert "Unsupported provider" in response.json()["detail"]


class TestSettingsStore:
    """Unit tests for the SettingsStore class."""

    def test_encryption_round_trip(self, tmp_path):
        """Test that API keys are encrypted and can be decrypted."""
        from supervisor.api.settings import SettingsStore, Settings, ApiKeySettings

        store = SettingsStore(settings_dir=tmp_path / "settings")
        original_key = "sk-super-secret-key-12345678901234567890"

        # Save with encryption
        settings = Settings(api_keys=ApiKeySettings(openai_key=original_key))
        store.save(settings)

        # Load and verify decryption
        loaded = store.load()
        assert loaded.api_keys.openai_key == original_key

    def test_encrypted_file_not_readable(self, tmp_path):
        """Test that the encrypted file doesn't contain plaintext keys."""
        from supervisor.api.settings import SettingsStore, Settings, ApiKeySettings

        store = SettingsStore(settings_dir=tmp_path / "settings")
        secret_key = "sk-super-secret-key-12345678901234567890"

        settings = Settings(api_keys=ApiKeySettings(openai_key=secret_key))
        store.save(settings)

        # Read raw file content
        settings_file = tmp_path / "settings" / "settings.json"
        raw_content = settings_file.read_text()

        # The secret key should NOT appear in plaintext
        assert secret_key not in raw_content

    def test_get_effective_api_key_priority(self, tmp_path, monkeypatch):
        """Test API key priority: request > settings > env."""
        from supervisor.api.settings import SettingsStore, Settings, ApiKeySettings

        store = SettingsStore(settings_dir=tmp_path / "settings")

        # Set up environment
        monkeypatch.setenv("OPENROUTER_API_KEY", "env-openrouter-key")
        monkeypatch.setenv("OPENAI_API_KEY", "env-openai-key")

        # Save settings
        settings = Settings(
            api_keys=ApiKeySettings(openrouter_key="settings-openrouter-key")
        )
        store.save(settings)

        # Request key should win
        key, use_or = store.get_effective_api_key(openrouter_key="request-key")
        assert key == "request-key"
        assert use_or is True

        # With no request key, settings should win
        key, use_or = store.get_effective_api_key()
        assert key == "settings-openrouter-key"
        assert use_or is True

    def test_get_effective_api_key_empty_fallback(self, tmp_path, monkeypatch):
        """Test that empty strings are treated as None."""
        from supervisor.api.settings import SettingsStore

        store = SettingsStore(settings_dir=tmp_path / "settings")

        # Set up environment
        monkeypatch.setenv("OPENAI_API_KEY", "env-openai-key")

        # Empty string should fall through to env
        key, use_or = store.get_effective_api_key(openai_key="", openrouter_key="")
        assert key == "env-openai-key"
        assert use_or is False

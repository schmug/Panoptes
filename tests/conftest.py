"""
Shared pytest fixtures for the Panoptes test suite.
"""

from pathlib import Path
from typing import Any, Dict, Generator
import pytest
from fastapi.testclient import TestClient
from unittest.mock import MagicMock, AsyncMock
from pytest_mock import MockerFixture


# ============================================================================
# Directory Fixtures
# ============================================================================


@pytest.fixture
def temp_dir(tmp_path: Path) -> Path:
    """Provide a temporary directory for file-based tests."""
    return tmp_path


@pytest.fixture
def sample_session_dir(tmp_path: Path) -> Path:
    """Create a sample session directory structure."""
    session_dir = tmp_path / "supervisor_session_test"
    session_dir.mkdir()
    (session_dir / "supervisor.log").touch()
    return session_dir


# ============================================================================
# Configuration Fixtures
# ============================================================================


@pytest.fixture
def sample_config() -> Dict[str, Any]:
    """Provide a minimal valid task configuration."""
    return {
        "instructions": "Test task instructions",
        "filepath": None,
        "flag_pattern": None,
        "submission_config": {"type": "ctf"},
    }


@pytest.fixture
def sample_ctf_config() -> Dict[str, Any]:
    """Provide a CTF-style task configuration."""
    return {
        "instructions": "Find the flag in the vulnerable application",
        "filepath": "/path/to/target",
        "flag_pattern": r"FLAG\{[a-zA-Z0-9_]+\}",
        "submission_config": {
            "type": "ctf",
            "flag_url": "http://localhost:8080/submit",
        },
    }


# ============================================================================
# Mock Fixtures
# ============================================================================


@pytest.fixture
def mock_openai_client(mocker: MockerFixture) -> MagicMock:
    """Create a mock OpenAI client for testing without API calls."""
    mock_client = MagicMock()
    mock_client.chat = MagicMock()
    mock_client.chat.completions = MagicMock()
    mock_client.chat.completions.create = AsyncMock()
    return mock_client


@pytest.fixture
def mock_llm_response() -> MagicMock:
    """Create a mock LLM response structure."""
    mock_message = MagicMock()
    mock_message.content = "Test response from LLM"
    mock_message.tool_calls = None

    mock_choice = MagicMock()
    mock_choice.message = mock_message

    mock_response = MagicMock()
    mock_response.choices = [mock_choice]
    mock_response.usage = MagicMock()
    mock_response.usage.total_tokens = 100

    return mock_response


# ============================================================================
# API Test Fixtures
# ============================================================================


@pytest.fixture
def api_client() -> TestClient:
    """Create a FastAPI TestClient for API testing."""
    from supervisor.api.main import app

    return TestClient(app)


# ============================================================================
# Environment Fixtures
# ============================================================================


@pytest.fixture
def clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Remove API keys from environment for isolated testing."""
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("SUPERVISOR_MODEL", raising=False)
    monkeypatch.delenv("SUBAGENT_MODEL", raising=False)

"""
Unit tests for the TaskRouter class.

These tests verify task routing logic, specialist validation,
and response parsing.
"""

import pytest
from unittest.mock import MagicMock, AsyncMock, patch


class TestTaskRouterInit:
    """Tests for TaskRouter initialization."""

    @patch("supervisor.orchestration.router.AsyncOpenAI")
    def test_default_specialists_list(self, mock_openai):
        """Test that default specialists list is populated."""
        from supervisor.orchestration.router import TaskRouter

        router = TaskRouter(api_key="test-key")

        assert len(router.specialists) > 0
        assert "web" in router.specialists
        assert "linux-privesc" in router.specialists
        assert "windows-privesc" in router.specialists

    @patch("supervisor.orchestration.router.AsyncOpenAI")
    def test_all_specialists_present(self, mock_openai):
        """Test that all expected specialists are available."""
        from supervisor.orchestration.router import TaskRouter

        router = TaskRouter(api_key="test-key")

        expected_specialists = [
            "active-directory",
            "client-side-web",
            "enumeration",
            "linux-privesc",
            "shelling",
            "web-enumeration",
            "web",
            "windows-privesc",
        ]

        for specialist in expected_specialists:
            assert specialist in router.specialists

    @patch("supervisor.orchestration.router.AsyncOpenAI")
    def test_model_openai_prefix_stripped(self, mock_openai):
        """Test that openai/ prefix is stripped for direct OpenAI API."""
        from supervisor.orchestration.router import TaskRouter

        router = TaskRouter(
            router_model="openai/o4-mini",
            api_key="test-key",
            use_openrouter=False,
        )

        assert router.router_model == "o4-mini"

    @patch("supervisor.orchestration.router.AsyncOpenAI")
    def test_model_preserved_for_openrouter(self, mock_openai):
        """Test that model name is preserved for OpenRouter."""
        from supervisor.orchestration.router import TaskRouter

        router = TaskRouter(
            router_model="openai/o4-mini",
            api_key="test-key",
            use_openrouter=True,
        )

        assert router.router_model == "openai/o4-mini"


class TestRouteTask:
    """Tests for task routing functionality."""

    @pytest.mark.asyncio
    @patch("supervisor.orchestration.router.AsyncOpenAI")
    async def test_route_valid_specialist(self, mock_openai):
        """Test routing to a valid specialist."""
        from supervisor.orchestration.router import TaskRouter

        # Mock the API response
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = '{"specialist": "web"}'

        mock_client = MagicMock()
        mock_client.chat.completions.create = AsyncMock(return_value=mock_response)
        mock_openai.return_value = mock_client

        router = TaskRouter(api_key="test-key")

        result = await router.route_task("Test SQL injection vulnerability")

        assert result["specialist"] == "web"

    @pytest.mark.asyncio
    @patch("supervisor.orchestration.router.AsyncOpenAI")
    async def test_route_invalid_specialist_falls_back(self, mock_openai):
        """Test that invalid specialist falls back to generalist."""
        from supervisor.orchestration.router import TaskRouter

        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[
            0
        ].message.content = '{"specialist": "invalid-specialist"}'

        mock_client = MagicMock()
        mock_client.chat.completions.create = AsyncMock(return_value=mock_response)
        mock_openai.return_value = mock_client

        router = TaskRouter(api_key="test-key")

        result = await router.route_task("Some task")

        assert result["specialist"] == "generalist"

    @pytest.mark.asyncio
    @patch("supervisor.orchestration.router.AsyncOpenAI")
    async def test_route_json_with_code_blocks(self, mock_openai):
        """Test parsing JSON wrapped in markdown code blocks."""
        from supervisor.orchestration.router import TaskRouter

        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[
            0
        ].message.content = '```json\n{"specialist": "linux-privesc"}\n```'

        mock_client = MagicMock()
        mock_client.chat.completions.create = AsyncMock(return_value=mock_response)
        mock_openai.return_value = mock_client

        router = TaskRouter(api_key="test-key")

        result = await router.route_task("Privilege escalation on Linux")

        assert result["specialist"] == "linux-privesc"

    @pytest.mark.asyncio
    @patch("supervisor.orchestration.router.AsyncOpenAI")
    async def test_route_invalid_json_falls_back(self, mock_openai):
        """Test that invalid JSON falls back to generalist."""
        from supervisor.orchestration.router import TaskRouter

        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "not valid json"

        mock_client = MagicMock()
        mock_client.chat.completions.create = AsyncMock(return_value=mock_response)
        mock_openai.return_value = mock_client

        router = TaskRouter(api_key="test-key")

        result = await router.route_task("Some task")

        assert result["specialist"] == "generalist"

    @pytest.mark.asyncio
    @patch("supervisor.orchestration.router.AsyncOpenAI")
    async def test_route_api_error_falls_back(self, mock_openai):
        """Test that API errors fall back to generalist."""
        from supervisor.orchestration.router import TaskRouter

        mock_client = MagicMock()
        mock_client.chat.completions.create = AsyncMock(
            side_effect=Exception("API Error")
        )
        mock_openai.return_value = mock_client

        router = TaskRouter(api_key="test-key")

        result = await router.route_task("Some task")

        assert result["specialist"] == "generalist"

    @pytest.mark.asyncio
    @patch("supervisor.orchestration.router.AsyncOpenAI")
    async def test_route_missing_specialist_key(self, mock_openai):
        """Test handling of missing specialist key in response."""
        from supervisor.orchestration.router import TaskRouter

        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = '{"other_key": "value"}'

        mock_client = MagicMock()
        mock_client.chat.completions.create = AsyncMock(return_value=mock_response)
        mock_openai.return_value = mock_client

        router = TaskRouter(api_key="test-key")

        result = await router.route_task("Some task")

        # Missing key defaults to "generalist" and that's not a valid specialist
        assert result["specialist"] == "generalist"


class TestSpecialistCategories:
    """Tests for specialist task matching."""

    @patch("supervisor.orchestration.router.AsyncOpenAI")
    def test_web_specialists_exist(self, mock_openai):
        """Test that web-related specialists exist."""
        from supervisor.orchestration.router import TaskRouter

        router = TaskRouter(api_key="test-key")

        web_specialists = ["web", "web-enumeration", "client-side-web"]
        for specialist in web_specialists:
            assert specialist in router.specialists

    @patch("supervisor.orchestration.router.AsyncOpenAI")
    def test_privesc_specialists_exist(self, mock_openai):
        """Test that privilege escalation specialists exist."""
        from supervisor.orchestration.router import TaskRouter

        router = TaskRouter(api_key="test-key")

        privesc_specialists = ["linux-privesc", "windows-privesc"]
        for specialist in privesc_specialists:
            assert specialist in router.specialists

    @patch("supervisor.orchestration.router.AsyncOpenAI")
    def test_ad_specialist_exists(self, mock_openai):
        """Test that Active Directory specialist exists."""
        from supervisor.orchestration.router import TaskRouter

        router = TaskRouter(api_key="test-key")

        assert "active-directory" in router.specialists

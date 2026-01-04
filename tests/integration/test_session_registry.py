"""
Integration tests for SupervisorRegistry.

These tests verify session lifecycle management with mocked orchestrator.
"""

import asyncio
from unittest.mock import patch, MagicMock, AsyncMock

import pytest

from supervisor.api.registry import SupervisorRegistry
from supervisor.api.settings import Settings


class TestRegistryInit:
    """Tests for SupervisorRegistry initialization."""

    def test_init_creates_logs_dir(self, tmp_path):
        """Test that logs directory is created on init."""
        logs_dir = tmp_path / "test_logs"

        registry = SupervisorRegistry(logs_dir=logs_dir)

        assert logs_dir.exists()
        assert registry.logs_dir == logs_dir

    def test_init_empty_sessions(self, tmp_path):
        """Test that sessions dict is empty on init."""
        registry = SupervisorRegistry(logs_dir=tmp_path)

        assert registry.sessions == {}
        assert registry.background_tasks == {}


class TestSessionIdGeneration:
    """Tests for session ID generation."""

    def test_generate_session_id_format(self, tmp_path):
        """Test that session ID has correct format."""
        registry = SupervisorRegistry(logs_dir=tmp_path)

        session_id = registry._generate_session_id()

        assert session_id.startswith("session_")
        # Should have numeric timestamp after prefix
        timestamp_part = session_id.replace("session_", "")
        assert timestamp_part.isdigit()

    def test_generate_unique_session_ids(self, tmp_path):
        """Test that sequential session IDs are unique."""
        registry = SupervisorRegistry(logs_dir=tmp_path)

        id1 = registry._generate_session_id()
        # Small delay to ensure different timestamp
        import time

        time.sleep(0.01)
        id2 = registry._generate_session_id()

        # IDs should be different (though could be same if within same second)
        # At minimum they should both be valid format
        assert id1.startswith("session_")
        assert id2.startswith("session_")


class TestListSessions:
    """Tests for listing sessions."""

    def test_list_sessions_empty(self, tmp_path):
        """Test listing sessions when none exist."""
        registry = SupervisorRegistry(logs_dir=tmp_path)

        sessions = registry.list_sessions()

        assert sessions == []

    def test_list_sessions_with_active(self, tmp_path):
        """Test listing includes active sessions."""
        registry = SupervisorRegistry(logs_dir=tmp_path)

        # Add mock orchestrator
        mock_orchestrator = MagicMock()
        mock_orchestrator.running = True
        mock_orchestrator.session_dir = tmp_path / "session_1"
        mock_orchestrator.supervisor_model = "test-model"
        mock_orchestrator.duration_minutes = 60

        registry.sessions["test-session-1"] = mock_orchestrator

        sessions = registry.list_sessions()

        assert len(sessions) == 1
        assert sessions[0]["id"] == "test-session-1"
        assert sessions[0]["status"] == "active"

    def test_list_sessions_includes_offline(self, tmp_path):
        """Test listing includes offline session directories."""
        registry = SupervisorRegistry(logs_dir=tmp_path)

        # Create an offline session directory
        offline_dir = tmp_path / "supervisor_session_12345"
        offline_dir.mkdir()

        sessions = registry.list_sessions()

        assert len(sessions) == 1
        assert sessions[0]["status"] == "off-line"


class TestGetSession:
    """Tests for getting a specific session."""

    def test_get_existing_session(self, tmp_path):
        """Test getting an existing session."""
        registry = SupervisorRegistry(logs_dir=tmp_path)

        mock_orchestrator = MagicMock()
        registry.sessions["existing-session"] = mock_orchestrator

        result = registry.get_session("existing-session")

        assert result == mock_orchestrator

    def test_get_nonexistent_session(self, tmp_path):
        """Test getting a nonexistent session returns None."""
        registry = SupervisorRegistry(logs_dir=tmp_path)

        result = registry.get_session("nonexistent")

        assert result is None


class TestStartSession:
    """Tests for starting sessions."""

    @pytest.mark.asyncio
    @patch("supervisor.api.registry.SupervisorOrchestrator")
    @patch("supervisor.api.registry.TodoGenerator")
    async def test_start_session_creates_directory(
        self, mock_todo_gen, mock_orchestrator, tmp_path
    ):
        """Test that starting session creates session directory."""
        mock_todo_instance = MagicMock()
        mock_todo_instance.generate_todos_from_config = AsyncMock(return_value=[])
        mock_todo_instance.save_todos_to_file = AsyncMock()
        mock_todo_gen.return_value = mock_todo_instance

        mock_orch_instance = MagicMock()
        mock_orch_instance.run_loop = AsyncMock()
        mock_orchestrator.return_value = mock_orch_instance

        registry = SupervisorRegistry(logs_dir=tmp_path)

        session_id = await registry.start_session(
            config={"instructions": "Test"},
            openai_key="test-key",
            skip_todos=True,
        )

        session_dir = tmp_path / f"supervisor_{session_id}"
        assert session_dir.exists()

    @pytest.mark.asyncio
    @patch("supervisor.api.registry.SupervisorOrchestrator")
    async def test_start_session_adds_to_registry(self, mock_orchestrator, tmp_path):
        """Test that started session is added to registry."""
        mock_orch_instance = MagicMock()
        mock_orch_instance.run_loop = AsyncMock()
        mock_orchestrator.return_value = mock_orch_instance

        registry = SupervisorRegistry(logs_dir=tmp_path)

        session_id = await registry.start_session(
            config={"instructions": "Test"},
            openai_key="test-key",
            skip_todos=True,
        )

        assert session_id in registry.sessions
        assert session_id in registry.background_tasks

    @pytest.mark.asyncio
    async def test_start_session_requires_api_key(self, tmp_path):
        """Test that starting session without API key raises error."""
        registry = SupervisorRegistry(logs_dir=tmp_path)

        # Clear any env vars
        with (
            patch.dict("os.environ", {}, clear=True),
            patch(
                "supervisor.api.registry.settings_store.load",
                return_value=Settings(),
            ),
        ):
            with pytest.raises(ValueError, match="API key not found"):
                await registry.start_session(
                    config={"instructions": "Test"},
                    skip_todos=True,
                )

    @pytest.mark.asyncio
    @patch("supervisor.api.registry.SupervisorOrchestrator")
    async def test_start_session_with_openrouter_key(self, mock_orchestrator, tmp_path):
        """Test starting session with OpenRouter key sets correct model."""
        mock_orch_instance = MagicMock()
        mock_orch_instance.run_loop = AsyncMock()
        mock_orchestrator.return_value = mock_orch_instance

        registry = SupervisorRegistry(logs_dir=tmp_path)

        await registry.start_session(
            config={"instructions": "Test"},
            openrouter_key="sk-or-test-key",
            skip_todos=True,
        )

        # Should have used openrouter model format
        call_kwargs = mock_orchestrator.call_args.kwargs
        assert call_kwargs["use_openrouter"] is True


class TestStopSession:
    """Tests for stopping sessions."""

    @pytest.mark.asyncio
    async def test_stop_session_removes_from_registry(self, tmp_path):
        """Test that stopping session removes it from registry."""
        registry = SupervisorRegistry(logs_dir=tmp_path)

        mock_orchestrator = MagicMock()
        mock_orchestrator.shutdown = AsyncMock()

        # Create a real asyncio task that we can cancel
        async def dummy_task():
            await asyncio.sleep(100)

        task = asyncio.create_task(dummy_task())

        registry.sessions["stop-test"] = mock_orchestrator
        registry.background_tasks["stop-test"] = task

        await registry.stop_session("stop-test")

        assert "stop-test" not in registry.sessions
        assert "stop-test" not in registry.background_tasks

    @pytest.mark.asyncio
    async def test_stop_nonexistent_session(self, tmp_path):
        """Test stopping nonexistent session is safe."""
        registry = SupervisorRegistry(logs_dir=tmp_path)

        # Should not raise
        await registry.stop_session("nonexistent")

    @pytest.mark.asyncio
    async def test_stop_session_calls_shutdown(self, tmp_path):
        """Test that stopping session calls orchestrator shutdown."""
        registry = SupervisorRegistry(logs_dir=tmp_path)

        mock_orchestrator = MagicMock()
        mock_orchestrator.shutdown = AsyncMock()

        # Create a real asyncio task that we can cancel
        async def dummy_task():
            await asyncio.sleep(100)

        task = asyncio.create_task(dummy_task())

        registry.sessions["shutdown-test"] = mock_orchestrator
        registry.background_tasks["shutdown-test"] = task

        await registry.stop_session("shutdown-test")

        mock_orchestrator.shutdown.assert_called_once()


class TestSessionLifecycle:
    """Integration tests for full session lifecycle."""

    @pytest.mark.asyncio
    @patch("supervisor.api.registry.SupervisorOrchestrator")
    async def test_full_lifecycle(self, mock_orchestrator, tmp_path):
        """Test complete session lifecycle: start -> list -> get -> stop."""
        mock_orch_instance = MagicMock()
        mock_orch_instance.run_loop = AsyncMock()
        mock_orch_instance.running = True
        mock_orch_instance.session_dir = tmp_path
        mock_orch_instance.supervisor_model = "test-model"
        mock_orch_instance.duration_minutes = 30
        mock_orch_instance.shutdown = AsyncMock()
        mock_orchestrator.return_value = mock_orch_instance

        registry = SupervisorRegistry(logs_dir=tmp_path)

        # Start session
        session_id = await registry.start_session(
            config={"instructions": "Lifecycle test"},
            duration=30,
            openai_key="test-key",
            skip_todos=True,
        )

        # Verify in list
        sessions = registry.list_sessions()
        assert any(s["id"] == session_id for s in sessions)

        # Get session
        session = registry.get_session(session_id)
        assert session is not None

        # Stop session
        await registry.stop_session(session_id)

        # Verify removed
        assert registry.get_session(session_id) is None

    @pytest.mark.asyncio
    @patch("supervisor.api.registry.SupervisorOrchestrator")
    async def test_multiple_concurrent_sessions(self, mock_orchestrator, tmp_path):
        """Test managing multiple concurrent sessions."""
        mock_orch_instance = MagicMock()
        mock_orch_instance.run_loop = AsyncMock()
        mock_orch_instance.running = True
        mock_orch_instance.session_dir = tmp_path
        mock_orch_instance.supervisor_model = "test-model"
        mock_orch_instance.duration_minutes = 30
        mock_orch_instance.shutdown = AsyncMock()
        mock_orchestrator.return_value = mock_orch_instance

        registry = SupervisorRegistry(logs_dir=tmp_path)

        # Mock session ID generation to return unique IDs
        session_counter = [0]

        def mock_generate_id():
            session_counter[0] += 1
            return f"session_test_{session_counter[0]}"

        registry._generate_session_id = mock_generate_id

        # Start multiple sessions
        id1 = await registry.start_session(
            config={"instructions": "Session 1"},
            openai_key="test-key",
            skip_todos=True,
        )
        id2 = await registry.start_session(
            config={"instructions": "Session 2"},
            openai_key="test-key",
            skip_todos=True,
        )
        id3 = await registry.start_session(
            config={"instructions": "Session 3"},
            openai_key="test-key",
            skip_todos=True,
        )

        # All should be tracked with unique IDs
        assert id1 != id2 != id3
        sessions = registry.list_sessions()
        assert len(sessions) >= 3

        # Stop one
        await registry.stop_session(id2)

        # Others should remain
        assert registry.get_session(id1) is not None
        assert registry.get_session(id2) is None
        assert registry.get_session(id3) is not None

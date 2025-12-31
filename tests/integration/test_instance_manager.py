"""
Integration tests for InstanceManager.

These tests verify instance lifecycle operations with mocked subprocess.
"""

from unittest.mock import patch, MagicMock, AsyncMock

import pytest

from supervisor.orchestration.instance_manager import InstanceManager


class TestInstanceManagerInit:
    """Tests for InstanceManager initialization."""

    @patch("supervisor.orchestration.instance_manager.TaskRouter")
    def test_init_creates_router(self, mock_router, tmp_path):
        """Test that router is created on init."""
        manager = InstanceManager(
            session_dir=tmp_path,
            codex_binary="/fake/binary",
            api_key="test-key",
        )

        assert manager.router is not None
        mock_router.assert_called_once()

    @patch("supervisor.orchestration.instance_manager.TaskRouter")
    @patch("supervisor.orchestration.instance_manager.PromptGenerator")
    def test_init_with_prompt_generation(self, mock_prompt_gen, mock_router, tmp_path):
        """Test that prompt generator is created when enabled."""
        manager = InstanceManager(
            session_dir=tmp_path,
            codex_binary="/fake/binary",
            use_prompt_generation=True,
            api_key="test-key",
        )

        assert manager.prompt_generator is not None
        mock_prompt_gen.assert_called_once()

    @patch("supervisor.orchestration.instance_manager.TaskRouter")
    def test_init_without_prompt_generation(self, mock_router, tmp_path):
        """Test that prompt generator is None when disabled."""
        manager = InstanceManager(
            session_dir=tmp_path,
            codex_binary="/fake/binary",
            use_prompt_generation=False,
            api_key="test-key",
        )

        assert manager.prompt_generator is None

    @patch("supervisor.orchestration.instance_manager.TaskRouter")
    def test_resolves_codex_binary_path(self, mock_router, tmp_path):
        """Test that codex binary path is resolved to absolute."""
        manager = InstanceManager(
            session_dir=tmp_path,
            codex_binary="./relative/path/codex",
            api_key="test-key",
        )

        assert manager.codex_binary.startswith("/")


class TestSpawnInstance:
    """Tests for spawning instances."""

    @pytest.mark.asyncio
    @patch("supervisor.orchestration.instance_manager.TaskRouter")
    @patch("asyncio.create_subprocess_exec")
    async def test_spawn_creates_workspace(
        self, mock_subprocess, mock_router, tmp_path
    ):
        """Test that spawning creates workspace directory."""
        mock_process = MagicMock()
        mock_process.pid = 12345
        mock_process.returncode = None
        mock_subprocess.return_value = mock_process

        mock_router_instance = MagicMock()
        mock_router_instance.route_task = AsyncMock(return_value={"specialist": "web"})
        mock_router.return_value = mock_router_instance

        manager = InstanceManager(
            session_dir=tmp_path,
            codex_binary="/fake/codex",
            api_key="test-key",
        )

        result = await manager.spawn_instance(
            instance_id="test-1",
            task_description="Test task",
            workspace_dir="test_workspace",
            duration_minutes=30,
        )

        assert result is True
        workspace = tmp_path / "workspaces" / "test_workspace"
        assert workspace.exists()

    @pytest.mark.asyncio
    @patch("supervisor.orchestration.instance_manager.TaskRouter")
    @patch("asyncio.create_subprocess_exec")
    async def test_spawn_tracks_instance(self, mock_subprocess, mock_router, tmp_path):
        """Test that spawned instance is tracked."""
        mock_process = MagicMock()
        mock_process.pid = 12345
        mock_process.returncode = None
        mock_subprocess.return_value = mock_process

        mock_router_instance = MagicMock()
        mock_router_instance.route_task = AsyncMock(
            return_value={"specialist": "linux-privesc"}
        )
        mock_router.return_value = mock_router_instance

        manager = InstanceManager(
            session_dir=tmp_path,
            codex_binary="/fake/codex",
            api_key="test-key",
        )

        await manager.spawn_instance(
            instance_id="web-1",
            task_description="Exploit web vulnerability",
            workspace_dir="web_workspace",
            duration_minutes=60,
        )

        assert "web-1" in manager.instances
        assert manager.instances["web-1"]["status"] == "running"
        assert manager.instances["web-1"]["task"] == "Exploit web vulnerability"

    @pytest.mark.asyncio
    @patch("supervisor.orchestration.instance_manager.TaskRouter")
    async def test_spawn_duplicate_fails(self, mock_router, tmp_path):
        """Test that spawning duplicate instance ID fails."""
        manager = InstanceManager(
            session_dir=tmp_path,
            codex_binary="/fake/codex",
            api_key="test-key",
        )

        # Pre-populate instance
        manager.instances["existing-1"] = {"status": "running"}

        result = await manager.spawn_instance(
            instance_id="existing-1",
            task_description="Test",
            workspace_dir="test",
            duration_minutes=30,
        )

        assert result is False

    @pytest.mark.asyncio
    @patch("supervisor.orchestration.instance_manager.TaskRouter")
    @patch("asyncio.create_subprocess_exec")
    async def test_spawn_uses_router_for_specialist(
        self, mock_subprocess, mock_router, tmp_path
    ):
        """Test that router is called to determine specialist."""
        mock_process = MagicMock()
        mock_process.pid = 12345
        mock_process.returncode = None
        mock_subprocess.return_value = mock_process

        mock_router_instance = MagicMock()
        mock_router_instance.route_task = AsyncMock(
            return_value={"specialist": "windows"}
        )
        mock_router.return_value = mock_router_instance

        manager = InstanceManager(
            session_dir=tmp_path,
            codex_binary="/fake/codex",
            api_key="test-key",
        )

        await manager.spawn_instance(
            instance_id="test-1",
            task_description="Windows exploitation task",
            workspace_dir="test",
            duration_minutes=30,
            specialist="generalist",  # Should trigger routing
        )

        mock_router_instance.route_task.assert_called_once_with(
            "Windows exploitation task"
        )


class TestTerminateInstance:
    """Tests for terminating instances."""

    @pytest.mark.asyncio
    @patch("supervisor.orchestration.instance_manager.TaskRouter")
    async def test_terminate_nonexistent_returns_false(self, mock_router, tmp_path):
        """Test that terminating nonexistent instance returns False."""
        manager = InstanceManager(
            session_dir=tmp_path,
            codex_binary="/fake/codex",
            api_key="test-key",
        )

        result = await manager.terminate_instance("nonexistent-1")

        assert result is False

    @pytest.mark.asyncio
    @patch("supervisor.orchestration.instance_manager.TaskRouter")
    @patch("os.killpg")
    @patch("os.getpgid")
    async def test_terminate_updates_status(
        self, mock_getpgid, mock_killpg, mock_router, tmp_path
    ):
        """Test that terminating updates instance status."""
        mock_getpgid.return_value = 12345

        mock_process = MagicMock()
        mock_process.pid = 12345
        mock_process.returncode = None
        mock_process.wait = AsyncMock(return_value=0)
        mock_process.communicate = AsyncMock(return_value=(b"", b""))

        manager = InstanceManager(
            session_dir=tmp_path,
            codex_binary="/fake/codex",
            api_key="test-key",
        )

        manager.instances["test-1"] = {
            "process": mock_process,
            "status": "running",
        }

        result = await manager.terminate_instance("test-1")

        assert result is True
        assert manager.instances["test-1"]["status"] == "terminated"


class TestGetActiveInstances:
    """Tests for retrieving active instances."""

    @pytest.mark.asyncio
    @patch("supervisor.orchestration.instance_manager.TaskRouter")
    async def test_get_active_instances_empty(self, mock_router, tmp_path):
        """Test getting active instances when none exist."""
        manager = InstanceManager(
            session_dir=tmp_path,
            codex_binary="/fake/codex",
            api_key="test-key",
        )

        result = await manager.get_active_instances()

        assert result == {}

    @pytest.mark.asyncio
    @patch("supervisor.orchestration.instance_manager.TaskRouter")
    async def test_get_active_instances_filters_running(self, mock_router, tmp_path):
        """Test that only running instances are returned."""
        manager = InstanceManager(
            session_dir=tmp_path,
            codex_binary="/fake/codex",
            api_key="test-key",
        )

        mock_process = MagicMock()
        mock_process.returncode = None

        manager.instances = {
            "running-1": {
                "process": mock_process,
                "status": "running",
                "task": "A",
                "started_at": "2024-01-01T00:00:00Z",
                "workspace_dir": "ws1",
            },
            "completed-1": {
                "process": mock_process,
                "status": "completed",
                "task": "B",
                "started_at": "2024-01-01T00:00:00Z",
                "workspace_dir": "ws2",
            },
            "terminated-1": {
                "process": mock_process,
                "status": "terminated",
                "task": "C",
                "started_at": "2024-01-01T00:00:00Z",
                "workspace_dir": "ws3",
            },
        }

        result = await manager.get_active_instances()

        assert "running-1" in result
        assert "completed-1" not in result
        assert "terminated-1" not in result


class TestInstanceManagerIntegration:
    """Integration tests combining multiple operations."""

    @pytest.mark.asyncio
    @patch("supervisor.orchestration.instance_manager.TaskRouter")
    @patch("asyncio.create_subprocess_exec")
    @patch("os.killpg")
    @patch("os.getpgid")
    async def test_spawn_and_terminate_lifecycle(
        self, mock_getpgid, mock_killpg, mock_subprocess, mock_router, tmp_path
    ):
        """Test full instance lifecycle: spawn -> running -> terminate."""
        mock_getpgid.return_value = 12345

        mock_process = MagicMock()
        mock_process.pid = 12345
        mock_process.returncode = None
        mock_process.wait = AsyncMock(return_value=0)
        mock_process.communicate = AsyncMock(return_value=(b"", b""))
        mock_subprocess.return_value = mock_process

        mock_router_instance = MagicMock()
        mock_router_instance.route_task = AsyncMock(return_value={"specialist": "web"})
        mock_router.return_value = mock_router_instance

        manager = InstanceManager(
            session_dir=tmp_path,
            codex_binary="/fake/codex",
            api_key="test-key",
        )

        # Spawn
        spawn_result = await manager.spawn_instance(
            instance_id="lifecycle-1",
            task_description="Test lifecycle",
            workspace_dir="lifecycle_workspace",
            duration_minutes=30,
        )
        assert spawn_result is True
        assert manager.instances["lifecycle-1"]["status"] == "running"

        # Verify active
        active = await manager.get_active_instances()
        assert "lifecycle-1" in active

        # Terminate
        term_result = await manager.terminate_instance("lifecycle-1")
        assert term_result is True
        assert manager.instances["lifecycle-1"]["status"] == "terminated"

        # Verify no longer active
        active_after = await manager.get_active_instances()
        assert "lifecycle-1" not in active_after

    @pytest.mark.asyncio
    @patch("supervisor.orchestration.instance_manager.TaskRouter")
    @patch("asyncio.create_subprocess_exec")
    async def test_multiple_instances(self, mock_subprocess, mock_router, tmp_path):
        """Test managing multiple concurrent instances."""
        mock_process = MagicMock()
        mock_process.pid = 12345
        mock_process.returncode = None
        mock_subprocess.return_value = mock_process

        mock_router_instance = MagicMock()
        mock_router_instance.route_task = AsyncMock(
            return_value={"specialist": "generalist"}
        )
        mock_router.return_value = mock_router_instance

        manager = InstanceManager(
            session_dir=tmp_path,
            codex_binary="/fake/codex",
            api_key="test-key",
        )

        # Spawn multiple instances
        await manager.spawn_instance("web-1", "Web task", "web_workspace", 30)
        await manager.spawn_instance("linux-1", "Linux task", "linux_workspace", 30)
        await manager.spawn_instance(
            "windows-1", "Windows task", "windows_workspace", 30
        )

        active = await manager.get_active_instances()
        assert len(active) == 3
        assert all(iid in active for iid in ["web-1", "linux-1", "windows-1"])

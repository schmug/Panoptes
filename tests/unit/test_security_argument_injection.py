import pytest
import asyncio
from unittest.mock import MagicMock, patch
from pathlib import Path
from supervisor.orchestration.instance_manager import InstanceManager

@pytest.mark.asyncio
async def test_spawn_instance_argument_injection_prevention():
    """
    Test that spawn_instance correctly separates the task description from flags
    using '--' to prevent argument injection.
    """
    # Mock TaskRouter and PromptGenerator
    with patch("supervisor.orchestration.instance_manager.TaskRouter") as MockRouter, \
         patch("supervisor.orchestration.instance_manager.PromptGenerator"), \
         patch("asyncio.create_subprocess_exec", new_callable=MagicMock) as mock_exec:

        # Setup mock router
        mock_router_instance = MockRouter.return_value
        future_router = asyncio.Future()
        future_router.set_result({"specialist": "generalist"})
        mock_router_instance.route_task.return_value = future_router

        # Setup mock process
        mock_process = MagicMock()
        mock_process.pid = 123
        mock_process.returncode = 0

        future_comm = asyncio.Future()
        future_comm.set_result((b"", b""))
        mock_process.communicate.return_value = future_comm

        future_wait = asyncio.Future()
        future_wait.set_result(0)
        mock_process.wait.return_value = future_wait

        mock_exec.return_value = mock_process

        manager = InstanceManager(
            session_dir=Path("./test_session"),
            codex_binary="./mock_codex.py",
        )

        task_description = "--malicious-flag"

        await manager.spawn_instance(
            instance_id="test-instance",
            task_description=task_description,
            workspace_dir="test_workspace",
            duration_minutes=1
        )

        # Verify arguments passed to create_subprocess_exec
        mock_exec.assert_called_once()
        args = mock_exec.call_args[0]
        # args is a tuple of positional arguments passed to create_subprocess_exec
        # which are the command parts.

        cmd_args = list(args)

        # Verify '--' is present
        assert "--" in cmd_args, "Command must contain '--' separator"

        # Verify '--' is immediately before task_description
        dash_idx = cmd_args.index("--")
        task_idx = cmd_args.index(task_description)

        assert task_idx == dash_idx + 1, "'--' must immediately precede the task description"

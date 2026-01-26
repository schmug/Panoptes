import pytest
from unittest.mock import MagicMock, patch
from pathlib import Path
from supervisor.orchestration.instance_manager import InstanceManager

@pytest.mark.asyncio
async def test_spawn_instance_argument_injection(tmp_path):
    """
    Test that spawn_instance uses '--' to prevent argument injection
    when task_description starts with a hyphen.
    """
    session_dir = tmp_path / "session"
    session_dir.mkdir()

    with patch("supervisor.orchestration.instance_manager.TaskRouter"), \
         patch("supervisor.orchestration.instance_manager.PromptGenerator"), \
         patch("asyncio.create_subprocess_exec", new_callable=MagicMock) as mock_exec:

        instance_manager = InstanceManager(
            session_dir=session_dir,
            codex_binary="/usr/bin/codex",
            api_key="dummy",
        )

        mock_process = MagicMock()
        mock_process.pid = 1234

        # Make mock_exec return an awaitable that returns mock_process
        async def mock_create_subprocess_exec(*args, **kwargs):
            return mock_process

        mock_exec.side_effect = mock_create_subprocess_exec

        # Malicious task description that looks like a flag
        task_description = "--malicious-flag"

        await instance_manager.spawn_instance(
            instance_id="inst-1",
            task_description=task_description,
            workspace_dir=str(session_dir / "workspaces" / "inst-1"),
            duration_minutes=60
        )

        mock_exec.assert_called_once()
        call_args = mock_exec.call_args[0]
        cmd_args = call_args[1:] # Skip program name

        print(f"DEBUG: Command args: {cmd_args}")

        # We expect '--' to be present before the task description
        if "--" not in cmd_args:
             pytest.fail(f"Missing '--' delimiter. Args: {cmd_args}")

        # Verify order: ... '--', task_description
        dash_index = cmd_args.index("--")
        assert cmd_args[dash_index + 1] == task_description

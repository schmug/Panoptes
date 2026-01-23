import pytest
from unittest.mock import MagicMock, patch
from pathlib import Path
import os


@pytest.mark.asyncio
async def test_spawn_instance_argument_injection(tmp_path):
    """
    Test that spawn_instance prevents argument injection by using '--' separator.
    """
    # Patch dependencies before import
    with (
        patch("supervisor.orchestration.instance_manager.TaskRouter"),
        patch("supervisor.orchestration.instance_manager.PromptGenerator"),
    ):
        from supervisor.orchestration.instance_manager import InstanceManager

        # Mock dependencies
        mock_codex_binary = "/bin/codex"
        session_dir = tmp_path / "session"
        session_dir.mkdir()

        manager = InstanceManager(
            session_dir=session_dir,
            codex_binary=mock_codex_binary,
        )

        # Malicious task description trying to inject a flag
        malicious_task = "--dangerous-flag"
        instance_id = "test_instance"

        # Patch asyncio.create_subprocess_exec to intercept the command
        with patch("asyncio.create_subprocess_exec") as mock_exec:
            mock_process = MagicMock()
            mock_process.pid = 1234
            mock_exec.return_value = mock_process

            await manager.spawn_instance(
                instance_id=instance_id,
                task_description=malicious_task,
                workspace_dir=str(tmp_path / "workspace"),
                duration_minutes=60,
                specialist="generalist",  # Skip router logic
            )

            mock_exec.assert_called_once()
            args = mock_exec.call_args[0]

            # args[0] is binary, args[1] is "exec", ...
            # We expect to find "--" before the task description

            print(f"\nCaught args: {args}")

            # Check that "--" is in arguments
            assert "--" in args, (
                "Security separator '--' missing from command arguments"
            )

            # Check that task_description is after "--"
            # Note: index() raises ValueError if not found, which is fine (test fails)
            separator_index = args.index("--")

            # Find the task description index. It might appear multiple times if we are unlucky,
            # but here it should be the last one.
            # We want to ensure the ONE that is intended as task description is after --.
            # In the current implementation (and fix), it is appended at the end.

            assert args[-1] == malicious_task
            assert args[-2] == "--"

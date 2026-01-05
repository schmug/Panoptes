import asyncio
import os
import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from supervisor.tools import SupervisorTools
from supervisor.nuclei import run_nuclei_scan

@pytest.mark.asyncio
async def test_nuclei_binary_injection(tmp_path):
    """
    Test that nuclei binary path cannot be injected via configuration.
    This simulates a scenario where an attacker tries to execute an arbitrary command
    by controlling the 'binary' field in the nuclei configuration.
    """

    # Mock orchestrator and config
    mock_orchestrator = MagicMock()
    mock_orchestrator.config = {
        "nuclei": {
            "binary": "/bin/echo", # Attacker controlled binary
            "enabled": True,
            "target": "example.com"
        }
    }

    # Mock run_nuclei_scan to intercept the call
    with patch("supervisor.tools.run_nuclei_scan", new_callable=AsyncMock) as mock_run_scan:
        mock_run_scan.return_value = {"findings": []}

        tools = SupervisorTools(
            instance_manager=MagicMock(),
            log_reader=MagicMock(),
            session_dir=tmp_path,
            orchestrator=mock_orchestrator,
        )

        # Trigger the tool call
        await tools.handle_tool_call("run_nuclei_scan", {"target": "example.com"})

        # Verify arguments passed to run_nuclei_scan
        call_kwargs = mock_run_scan.call_args.kwargs

        # This assertion should FAIL if the vulnerability exists
        # We expect nuclei_binary to be None (or not present), so it falls back to env var
        # If it is "/bin/echo", then the injection was successful

        # Current behavior (VULNERABLE): call_kwargs['nuclei_binary'] == "/bin/echo"
        # Desired behavior (SECURE): call_kwargs.get('nuclei_binary') is None

        # print(f"DEBUG: nuclei_binary passed to run_nuclei_scan: {call_kwargs.get('nuclei_binary')}")

        assert call_kwargs.get('nuclei_binary') is None, \
            f"Security Vulnerability: run_nuclei_scan received injected binary path: {call_kwargs.get('nuclei_binary')}"

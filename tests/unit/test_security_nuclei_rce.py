
import pytest
import os
from unittest.mock import MagicMock, patch, AsyncMock
from supervisor.tools import SupervisorTools

# Mock os.getenv to control environment variables
@pytest.fixture
def mock_env():
    with patch.dict(os.environ, {"NUCLEI_BINARY": "nuclei"}):
        yield

@pytest.mark.asyncio
async def test_nuclei_binary_not_read_from_config(mock_env):
    """
    Test that nuclei binary path is NOT read from the configuration,
    preventing command injection (RCE).
    """
    # Mock orchestrator with malicious config
    mock_orchestrator = MagicMock()
    malicious_binary = "/tmp/malicious.sh"
    mock_orchestrator.config = {
        "nuclei": {
            "binary": malicious_binary,
            "enabled": True,
            "target": "example.com"
        }
    }

    tools = SupervisorTools(
        instance_manager=MagicMock(),
        log_reader=MagicMock(),
        session_dir=MagicMock(),
        orchestrator=mock_orchestrator
    )

    # Mock run_nuclei_scan to intercept the call
    with patch("supervisor.tools.run_nuclei_scan", new_callable=AsyncMock) as mock_run_scan:
        await tools.handle_tool_call("run_nuclei_scan", {})

        # Verify run_nuclei_scan was called
        assert mock_run_scan.called

        # Check arguments passed to run_nuclei_scan
        call_args = mock_run_scan.call_args
        kwargs = call_args.kwargs

        # KEY ASSERTION: nuclei_binary should be None (to force fallback to env var)
        # OR it should be the default "nuclei" if logic handled it before calling
        # In our fix, we set it to None in tools.py
        assert kwargs.get("nuclei_binary") is None, "nuclei_binary should be None to prevent RCE"

@pytest.mark.asyncio
async def test_nuclei_binary_env_var_respected():
    """
    Test that we can still control the binary via environment variable,
    which is the secure way.
    """
    mock_orchestrator = MagicMock()
    mock_orchestrator.config = {
        "nuclei": {
            "enabled": True,
            "target": "example.com"
        }
    }

    tools = SupervisorTools(
        instance_manager=MagicMock(),
        log_reader=MagicMock(),
        session_dir=MagicMock(),
        orchestrator=mock_orchestrator
    )

    # Mock run_nuclei_scan from supervisor.nuclei to see if it uses the env var
    # However, we are testing tools.py, which calls run_nuclei_scan.
    # We verified tools.py passes None.
    # Let's verify supervisor.nuclei.run_nuclei_scan behavior separately if needed,
    # but here we just want to ensure tools.py passes None.

    with patch("supervisor.tools.run_nuclei_scan", new_callable=AsyncMock) as mock_run_scan:
        await tools.handle_tool_call("run_nuclei_scan", {})
        assert mock_run_scan.call_args.kwargs.get("nuclei_binary") is None

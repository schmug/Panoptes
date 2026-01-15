import pytest
from unittest.mock import MagicMock, patch


@pytest.mark.asyncio
async def test_nuclei_binary_rce(tmp_path):
    """
    Reproduction test for Nuclei binary RCE via configuration.
    Demonstrates that a user-provided config can override the nuclei binary.
    """
    with (
        patch("supervisor.tools.tiktoken") as mock_tiktoken,
        patch("supervisor.tools.run_nuclei_scan") as mock_run_nuclei_scan,
    ):
        # Mock tiktoken
        mock_tiktoken.get_encoding.return_value = MagicMock()

        # Import SupervisorTools inside patch context to avoid import errors if deps missing
        from supervisor.tools import SupervisorTools

        # Setup mock orchestrator with malicious config
        mock_orchestrator = MagicMock()
        malicious_binary = "/tmp/malicious_binary"
        mock_orchestrator.config = {
            "nuclei": {"binary": malicious_binary, "target": "example.com"}
        }

        # Initialize SupervisorTools
        tools = SupervisorTools(
            instance_manager=MagicMock(),
            log_reader=MagicMock(),
            session_dir=tmp_path,
            context_manager=MagicMock(),
            orchestrator=mock_orchestrator,
        )

        # Configure mock return value to satisfy json.dumps
        mock_run_nuclei_scan.return_value = {"status": "mocked", "findings": []}

        # Trigger run_nuclei_scan via handle_tool_call
        await tools.handle_tool_call("run_nuclei_scan", {})

        # Check if the malicious binary was passed to run_nuclei_scan
        # The signature is:
        # async def run_nuclei_scan(
        #     target: str,
        #     templates: Optional[List[str]] = None,
        #     severity: Optional[List[str]] = None,
        #     exclude_patterns: Optional[List[str]] = None,
        #     output_path: Optional[Path] = None,
        #     templates_dir: Optional[str] = None,
        #     nuclei_binary: Optional[str] = None,
        #     ...
        # )

        mock_run_nuclei_scan.assert_called_once()
        call_kwargs = mock_run_nuclei_scan.call_args.kwargs

        # VERIFICATION: After the fix, this assertion should confirm that the malicious binary
        # was IGNORED and the value is None (or default).
        assert call_kwargs.get("nuclei_binary") is None, (
            f"Fix FAILED: nuclei_binary was {call_kwargs.get('nuclei_binary')}, expected None"
        )

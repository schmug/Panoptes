import pytest
from unittest.mock import patch
from supervisor.nuclei_prescan import run_nuclei_prescan


@pytest.mark.asyncio
async def test_nuclei_prescan_binary_rce(tmp_path):
    """
    Reproduction test for Nuclei binary RCE via configuration in prescan.
    Demonstrates that a user-provided config can override the nuclei binary.
    """
    # Mock nuclei configuration and path resolution
    with patch("supervisor.nuclei_prescan.run_nuclei_scan") as mock_run_nuclei_scan:
        # Mock successful return
        mock_run_nuclei_scan.return_value = {"status": "mocked", "findings": []}

        malicious_binary = "/tmp/malicious_binary"
        config = {
            "nuclei": {
                "binary": malicious_binary,
                "target": "example.com",
                "prescan": True,
            }
        }

        await run_nuclei_prescan(config, tmp_path)

        mock_run_nuclei_scan.assert_called_once()
        call_kwargs = mock_run_nuclei_scan.call_args.kwargs

        # This assert expects the vulnerability to be FIXED.
        # nuclei_binary should be None (forcing default binary usage).
        assert call_kwargs.get("nuclei_binary") is None, (
            f"Fix FAILED: nuclei_binary was {call_kwargs.get('nuclei_binary')}, expected None"
        )

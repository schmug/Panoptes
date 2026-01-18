"""
Security tests for API endpoints.
"""

from unittest.mock import patch, AsyncMock


class TestSessionSecurity:
    """Tests for security related session constraints."""

    def test_codex_binary_ignored_in_create_session(self, api_client):
        """Test that passing codex_binary in the request is ignored or rejected."""

        with patch("supervisor.api.routers.sessions.registry") as mock_registry:
            mock_registry.start_session = AsyncMock(return_value="session-secure")

            # Try to inject a malicious binary path
            payload = {
                "config": {"instructions": "Test task"},
                "duration": 30,
                "codex_binary": "/bin/sh",
            }

            response = api_client.post("/sessions", json=payload)

            assert response.status_code == 200

            # Verify start_session was called
            mock_registry.start_session.assert_called_once()

            # Get the kwargs passed to start_session
            _, kwargs = mock_registry.start_session.call_args

            # Verify codex_binary was NOT passed from the payload
            # Depending on implementation, it might not be in kwargs (using default)
            # or it might be passed as the safe default.
            # But it definitely should NOT be /bin/sh
            if "codex_binary" in kwargs:
                assert kwargs["codex_binary"] != "/bin/sh"

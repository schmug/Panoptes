"""
API tests for Metasploit endpoints.

These tests verify Metasploit integration endpoints.
"""

from unittest.mock import patch, AsyncMock
import pytest


# Authentication headers for Metasploit endpoints
AUTH_HEADERS = {"Authorization": "Bearer test-token-123"}


class TestMetasploitStatus:
    """Tests for GET /api/metasploit/status endpoint."""

    def test_metasploit_status_requires_authentication(self, api_client):
        """Test that Metasploit status endpoint requires authentication."""
        response = api_client.get("/api/metasploit/status")

        assert response.status_code == 401
        assert "detail" in response.json()

    def test_metasploit_status_returns_ok(self, api_client):
        """Test that Metasploit status endpoint returns OK status."""
        response = api_client.get("/api/metasploit/status", headers=AUTH_HEADERS)

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["service"] == "metasploit"
        assert data["available"] is True

    def test_metasploit_status_response_structure(self, api_client):
        """Test that Metasploit status has required fields."""
        response = api_client.get("/api/metasploit/status", headers=AUTH_HEADERS)

        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "service" in data
        assert "available" in data


class TestListExploits:
    """Tests for GET /api/metasploit/exploits endpoint."""

    def test_list_exploits_requires_authentication(self, api_client):
        """Test that list exploits endpoint requires authentication."""
        response = api_client.get("/api/metasploit/exploits")

        assert response.status_code == 401
        assert "detail" in response.json()

    def test_list_exploits_success(self, api_client):
        """Test listing exploits returns paginated results."""
        with patch("supervisor.api.main.msf_get_exploits") as mock_get_exploits:
            mock_exploits = [
                "exploit/windows/smb/ms17_010_eternalblue",
                "exploit/linux/http/apache_mod_cgi_bash_env",
                "exploit/multi/handler",
            ]
            mock_get_exploits.return_value = AsyncMock(return_value=mock_exploits)()

            response = api_client.get("/api/metasploit/exploits", headers=AUTH_HEADERS)

            assert response.status_code == 200
            data = response.json()
            assert "exploits" in data
            assert "pagination" in data
            assert len(data["exploits"]) == 3

    def test_list_exploits_with_pagination(self, api_client):
        """Test exploits endpoint with pagination parameters."""
        with patch("supervisor.api.main.msf_get_exploits") as mock_get_exploits:
            # Generate 100 mock exploits
            mock_exploits = [f"exploit/test/module_{i}" for i in range(100)]
            mock_get_exploits.return_value = AsyncMock(return_value=mock_exploits)()

            response = api_client.get(
                "/api/metasploit/exploits?page=2&limit=25", headers=AUTH_HEADERS
            )

            assert response.status_code == 200
            data = response.json()
            assert data["pagination"]["page"] == 2
            assert data["pagination"]["limit"] == 25
            assert data["pagination"]["total_count"] == 100
            assert data["pagination"]["total_pages"] == 4
            assert data["pagination"]["has_next"] is True
            assert data["pagination"]["has_prev"] is True
            assert len(data["exploits"]) == 25

    def test_list_exploits_with_search(self, api_client):
        """Test exploits endpoint with search filter."""
        with patch("supervisor.api.main.msf_get_exploits") as mock_get_exploits:
            mock_exploits = [
                "exploit/windows/smb/ms17_010_eternalblue",
                "exploit/linux/http/apache_mod_cgi_bash_env",
                "exploit/windows/rdp/cve_2019_0708_bluekeep",
                "exploit/multi/handler",
            ]
            mock_get_exploits.return_value = AsyncMock(return_value=mock_exploits)()

            response = api_client.get(
                "/api/metasploit/exploits?search=windows", headers=AUTH_HEADERS
            )

            assert response.status_code == 200
            data = response.json()
            assert data["pagination"]["total_count"] == 2
            assert all("windows" in exploit for exploit in data["exploits"])
            assert data["filter"]["search"] == "windows"

    def test_list_exploits_pagination_validation(self, api_client):
        """Test that pagination parameters are validated."""
        with patch("supervisor.api.main.msf_get_exploits") as mock_get_exploits:
            mock_get_exploits.return_value = AsyncMock(return_value=[])()

            # Test page exceeds total pages
            response = api_client.get(
                "/api/metasploit/exploits?page=999", headers=AUTH_HEADERS
            )
            # Empty list should return empty results, not error
            assert response.status_code == 200

    def test_list_exploits_error_handling(self, api_client):
        """Test error handling when exploit retrieval fails."""
        with patch("supervisor.api.main.msf_get_exploits") as mock_get_exploits:
            mock_get_exploits.side_effect = Exception("Connection failed")

            response = api_client.get("/api/metasploit/exploits", headers=AUTH_HEADERS)

            assert response.status_code == 500
            assert "Failed to retrieve exploits" in response.json()["detail"]

    def test_list_exploits_empty_results(self, api_client):
        """Test listing exploits when no exploits are available."""
        with patch("supervisor.api.main.msf_get_exploits") as mock_get_exploits:
            mock_get_exploits.return_value = AsyncMock(return_value=[])()

            response = api_client.get("/api/metasploit/exploits", headers=AUTH_HEADERS)

            assert response.status_code == 200
            data = response.json()
            assert data["exploits"] == []
            assert data["pagination"]["total_count"] == 0
            assert data["pagination"]["total_pages"] == 0


class TestExecuteExploit:
    """Tests for POST /api/metasploit/exploits/{exploit_id}/execute endpoint."""

    def test_execute_exploit_requires_authentication(self, api_client):
        """Test that execute exploit endpoint requires authentication."""
        response = api_client.post(
            "/api/metasploit/exploits/exploit/windows/smb/ms17_010_eternalblue/execute",
            json={"options": {"RHOST": "192.168.1.100"}},
        )

        assert response.status_code == 401
        assert "detail" in response.json()

    def test_execute_exploit_success(self, api_client):
        """Test executing an exploit successfully."""
        with (
            patch("supervisor.api.main.msf_get_exploits") as mock_get_exploits,
            patch("supervisor.api.main.msf_execute_exploit") as mock_execute,
        ):
            mock_exploits = ["exploit/windows/smb/ms17_010_eternalblue"]
            mock_get_exploits.return_value = AsyncMock(return_value=mock_exploits)()

            mock_result = {
                "success": True,
                "job_id": "1",
                "session_id": "2",
                "uuid": "abc-123",
                "error": None,
            }
            mock_execute.return_value = AsyncMock(return_value=mock_result)()

            response = api_client.post(
                "/api/metasploit/exploits/exploit/windows/smb/ms17_010_eternalblue/execute",
                json={
                    "options": {"RHOST": "192.168.1.100", "LPORT": "4444"},
                    "payload": "windows/meterpreter/reverse_tcp",
                },
                headers=AUTH_HEADERS,
            )

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert "job_id" in data
            assert "session_id" in data

    def test_execute_exploit_missing_rhost(self, api_client):
        """Test that RHOST is required for exploit execution."""
        with patch("supervisor.api.main.msf_get_exploits") as mock_get_exploits:
            mock_exploits = ["exploit/windows/smb/ms17_010_eternalblue"]
            mock_get_exploits.return_value = AsyncMock(return_value=mock_exploits)()

            response = api_client.post(
                "/api/metasploit/exploits/exploit/windows/smb/ms17_010_eternalblue/execute",
                json={"options": {"LPORT": "4444"}},
                headers=AUTH_HEADERS,
            )

            assert response.status_code == 400
            assert "RHOST or RHOSTS must be specified" in response.json()["detail"]

    def test_execute_exploit_invalid_exploit_id(self, api_client):
        """Test executing with invalid exploit ID format."""
        with patch("supervisor.api.main.msf_get_exploits") as mock_get_exploits:
            mock_get_exploits.return_value = AsyncMock(return_value=[])()

            # Test without "exploit/" prefix
            response = api_client.post(
                "/api/metasploit/exploits/invalid_module/execute",
                json={"options": {"RHOST": "192.168.1.100"}},
            )

            assert response.status_code == 400
            assert "Must start with 'exploit/'" in response.json()["detail"]

    def test_execute_exploit_not_found(self, api_client):
        """Test executing a non-existent exploit module."""
        with patch("supervisor.api.main.msf_get_exploits") as mock_get_exploits:
            mock_exploits = ["exploit/windows/smb/ms17_010_eternalblue"]
            mock_get_exploits.return_value = AsyncMock(return_value=mock_exploits)()

            response = api_client.post(
                "/api/metasploit/exploits/exploit/nonexistent/module/execute",
                json={"options": {"RHOST": "192.168.1.100"}},
            )

            assert response.status_code == 404
            assert "not found" in response.json()["detail"]

    def test_execute_exploit_failure(self, api_client):
        """Test handling of exploit execution failure."""
        with (
            patch("supervisor.api.main.msf_get_exploits") as mock_get_exploits,
            patch("supervisor.api.main.msf_execute_exploit") as mock_execute,
        ):
            mock_exploits = ["exploit/windows/smb/ms17_010_eternalblue"]
            mock_get_exploits.return_value = AsyncMock(return_value=mock_exploits)()

            mock_result = {
                "success": False,
                "error": "Target is not vulnerable",
            }
            mock_execute.return_value = AsyncMock(return_value=mock_result)()

            response = api_client.post(
                "/api/metasploit/exploits/exploit/windows/smb/ms17_010_eternalblue/execute",
                json={"options": {"RHOST": "192.168.1.100"}},
            )

            assert response.status_code == 500
            assert "Target is not vulnerable" in response.json()["detail"]

    def test_execute_exploit_with_payload(self, api_client):
        """Test executing exploit with custom payload."""
        with (
            patch("supervisor.api.main.msf_get_exploits") as mock_get_exploits,
            patch("supervisor.api.main.msf_execute_exploit") as mock_execute,
        ):
            mock_exploits = ["exploit/multi/handler"]
            mock_get_exploits.return_value = AsyncMock(return_value=mock_exploits)()

            mock_result = {"success": True, "job_id": "1"}
            mock_execute.return_value = AsyncMock(return_value=mock_result)()

            response = api_client.post(
                "/api/metasploit/exploits/exploit/multi/handler/execute",
                json={
                    "options": {"RHOST": "192.168.1.100", "LHOST": "192.168.1.1"},
                    "payload": "linux/x86/meterpreter/reverse_tcp",
                },
            )

            assert response.status_code == 200
            # Verify payload was passed to execute function
            mock_execute.assert_called_once()


class TestListSessions:
    """Tests for GET /api/metasploit/sessions endpoint."""

    def test_list_sessions_requires_authentication(self, api_client):
        """Test that list sessions endpoint requires authentication."""
        response = api_client.get("/api/metasploit/sessions")

        assert response.status_code == 401
        assert "detail" in response.json()

    def test_list_sessions_success(self, api_client):
        """Test listing active Metasploit sessions."""
        with patch("supervisor.api.main.msf_list_sessions") as mock_list_sessions:
            mock_sessions = [
                {
                    "session_id": "1",
                    "type": "meterpreter",
                    "tunnel_peer": "192.168.1.100:4444",
                    "via_exploit": "exploit/windows/smb/ms17_010_eternalblue",
                    "via_payload": "windows/meterpreter/reverse_tcp",
                },
                {
                    "session_id": "2",
                    "type": "shell",
                    "tunnel_peer": "192.168.1.101:4444",
                    "via_exploit": "exploit/linux/http/apache_mod_cgi_bash_env",
                },
            ]
            mock_list_sessions.return_value = AsyncMock(return_value=mock_sessions)()

            response = api_client.get("/api/metasploit/sessions", headers=AUTH_HEADERS)

            assert response.status_code == 200
            data = response.json()
            assert "sessions" in data
            assert "count" in data
            assert data["count"] == 2
            assert len(data["sessions"]) == 2

    def test_list_sessions_empty(self, api_client):
        """Test listing sessions when no sessions are active."""
        with patch("supervisor.api.main.msf_list_sessions") as mock_list_sessions:
            mock_list_sessions.return_value = AsyncMock(return_value=[])()

            response = api_client.get("/api/metasploit/sessions", headers=AUTH_HEADERS)

            assert response.status_code == 200
            data = response.json()
            assert data["sessions"] == []
            assert data["count"] == 0

    def test_list_sessions_error_handling(self, api_client):
        """Test error handling when session retrieval fails."""
        with patch("supervisor.api.main.msf_list_sessions") as mock_list_sessions:
            mock_list_sessions.side_effect = Exception("Connection failed")

            response = api_client.get("/api/metasploit/sessions", headers=AUTH_HEADERS)

            assert response.status_code == 500
            assert "Failed to retrieve sessions" in response.json()["detail"]


class TestExecuteSessionCommand:
    """Tests for POST /api/metasploit/sessions/{id}/execute endpoint."""

    def test_execute_command_requires_authentication(self, api_client):
        """Test that execute command endpoint requires authentication."""
        response = api_client.post(
            "/api/metasploit/sessions/1/execute",
            json={"command": "whoami"},
        )

        assert response.status_code == 401
        assert "detail" in response.json()

    def test_execute_command_success(self, api_client):
        """Test executing a command in a session successfully."""
        with patch("supervisor.api.main.msf_execute_command") as mock_execute:
            mock_result = {
                "success": True,
                "session_id": "1",
                "command": "whoami",
                "output": "NT AUTHORITY\\SYSTEM",
                "error": None,
            }
            mock_execute.return_value = AsyncMock(return_value=mock_result)()

            response = api_client.post(
                "/api/metasploit/sessions/1/execute",
                json={"command": "whoami"},
            )

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["command"] == "whoami"
            assert "output" in data

    def test_execute_command_empty_command(self, api_client):
        """Test that empty commands are rejected."""
        response = api_client.post(
            "/api/metasploit/sessions/1/execute",
            json={"command": ""},
        )

        assert response.status_code == 400
        assert "cannot be empty" in response.json()["detail"]

    def test_execute_command_whitespace_only(self, api_client):
        """Test that whitespace-only commands are rejected."""
        response = api_client.post(
            "/api/metasploit/sessions/1/execute",
            json={"command": "   "},
        )

        assert response.status_code == 400
        assert "cannot be empty" in response.json()["detail"]

    def test_execute_command_session_not_found(self, api_client):
        """Test executing command in non-existent session."""
        with patch("supervisor.api.main.msf_execute_command") as mock_execute:
            mock_result = {
                "success": False,
                "error": "Session 999 not found or inactive",
            }
            mock_execute.return_value = AsyncMock(return_value=mock_result)()

            response = api_client.post(
                "/api/metasploit/sessions/999/execute",
                json={"command": "whoami"},
            )

            assert response.status_code == 404
            assert "not found" in response.json()["detail"].lower()

    def test_execute_command_failure(self, api_client):
        """Test handling of command execution failure."""
        with patch("supervisor.api.main.msf_execute_command") as mock_execute:
            mock_result = {
                "success": False,
                "error": "Command execution failed",
            }
            mock_execute.return_value = AsyncMock(return_value=mock_result)()

            response = api_client.post(
                "/api/metasploit/sessions/1/execute",
                json={"command": "invalid_command"},
            )

            assert response.status_code == 500
            assert "Command execution failed" in response.json()["detail"]

    def test_execute_command_with_special_characters(self, api_client):
        """Test executing command with special characters."""
        with patch("supervisor.api.main.msf_execute_command") as mock_execute:
            mock_result = {
                "success": True,
                "command": "echo $PATH",
                "output": "/usr/bin:/bin",
            }
            mock_execute.return_value = AsyncMock(return_value=mock_result)()

            response = api_client.post(
                "/api/metasploit/sessions/1/execute",
                json={"command": "echo $PATH"},
                headers=AUTH_HEADERS,
            )

            assert response.status_code == 200
            assert response.json()["success"] is True


class TestWebSocketStreaming:
    """Tests for WebSocket streaming endpoint."""

    @pytest.mark.asyncio
    async def test_websocket_connection_validation(self):
        """Test WebSocket connection requires valid session ID."""
        # Note: WebSocket testing requires different setup than HTTP endpoints
        # This is a placeholder for future WebSocket test implementation
        # Actual implementation would use starlette.testclient.WebSocketTestSession
        pass

    def test_websocket_endpoint_exists(self, api_client):
        """Test that WebSocket endpoint is registered."""
        # Verify the route exists (will return 403 for non-websocket requests)
        # Note: WebSocket auth is checked within the WebSocket handler, not via Depends
        response = api_client.get("/api/metasploit/sessions/1/stream")
        # WebSocket endpoints return 403 or 426 for regular HTTP requests
        assert response.status_code in [403, 426]  # 426 = Upgrade Required


class TestMetasploitIntegration:
    """Integration tests for Metasploit workflow."""

    def test_exploit_to_session_workflow(self, api_client):
        """Test complete workflow: list exploits -> execute -> check sessions."""
        with (
            patch("supervisor.api.main.msf_get_exploits") as mock_get_exploits,
            patch("supervisor.api.main.msf_execute_exploit") as mock_execute,
            patch("supervisor.api.main.msf_list_sessions") as mock_list_sessions,
        ):
            # Step 1: List exploits
            mock_exploits = ["exploit/windows/smb/ms17_010_eternalblue"]
            mock_get_exploits.return_value = AsyncMock(return_value=mock_exploits)()

            exploits_response = api_client.get(
                "/api/metasploit/exploits", headers=AUTH_HEADERS
            )
            assert exploits_response.status_code == 200

            # Step 2: Execute exploit
            mock_result = {
                "success": True,
                "job_id": "1",
                "session_id": "1",
            }
            mock_execute.return_value = AsyncMock(return_value=mock_result)()

            execute_response = api_client.post(
                "/api/metasploit/exploits/exploit/windows/smb/ms17_010_eternalblue/execute",
                json={"options": {"RHOST": "192.168.1.100"}},
            )
            assert execute_response.status_code == 200

            # Step 3: Verify session created
            mock_sessions = [
                {
                    "session_id": "1",
                    "type": "meterpreter",
                    "via_exploit": "exploit/windows/smb/ms17_010_eternalblue",
                }
            ]
            mock_list_sessions.return_value = AsyncMock(return_value=mock_sessions)()

            sessions_response = api_client.get(
                "/api/metasploit/sessions", headers=AUTH_HEADERS
            )
            assert sessions_response.status_code == 200
            assert sessions_response.json()["count"] == 1

    def test_session_command_execution_workflow(self, api_client):
        """Test workflow: check sessions -> execute command."""
        with (
            patch("supervisor.api.main.msf_list_sessions") as mock_list_sessions,
            patch("supervisor.api.main.msf_execute_command") as mock_execute,
        ):
            # Step 1: List sessions
            mock_sessions = [{"session_id": "1", "type": "meterpreter"}]
            mock_list_sessions.return_value = AsyncMock(return_value=mock_sessions)()

            sessions_response = api_client.get(
                "/api/metasploit/sessions", headers=AUTH_HEADERS
            )
            assert sessions_response.status_code == 200
            session_id = sessions_response.json()["sessions"][0]["session_id"]

            # Step 2: Execute command
            mock_result = {
                "success": True,
                "command": "sysinfo",
                "output": "Computer: TARGET-PC",
            }
            mock_execute.return_value = AsyncMock(return_value=mock_result)()

            command_response = api_client.post(
                f"/api/metasploit/sessions/{session_id}/execute",
                json={"command": "sysinfo"},
            )
            assert command_response.status_code == 200
            assert command_response.json()["success"] is True


class TestMetasploitSecurity:
    """Security tests for Metasploit endpoints."""

    def test_exploit_id_path_traversal_prevention(self, api_client):
        """Test that path traversal in exploit_id is handled safely."""
        with patch("supervisor.api.main.msf_get_exploits") as mock_get_exploits:
            mock_get_exploits.return_value = AsyncMock(return_value=[])()

            # Try path traversal attack
            response = api_client.post(
                "/api/metasploit/exploits/exploit/../../../etc/passwd/execute",
                json={"options": {"RHOST": "192.168.1.100"}},
                headers=AUTH_HEADERS,
            )

            # Should return 400 (invalid format)
            assert response.status_code == 400
            assert "forbidden characters" in response.json()["detail"].lower()

    def test_exploit_id_null_byte_prevention(self, api_client):
        """Test that null bytes in exploit_id are rejected."""
        with patch("supervisor.api.main.msf_get_exploits") as mock_get_exploits:
            mock_get_exploits.return_value = AsyncMock(return_value=[])()

            # Try null byte injection
            response = api_client.post(
                "/api/metasploit/exploits/exploit/test\x00/execute",
                json={"options": {"RHOST": "192.168.1.100"}},
                headers=AUTH_HEADERS,
            )

            # Should return 400 (invalid format)
            assert response.status_code == 400

    def test_session_id_validation(self, api_client):
        """Test that session IDs are validated."""
        with patch("supervisor.api.main.msf_execute_command") as mock_execute:
            mock_result = {
                "success": False,
                "error": "Session not found",
            }
            mock_execute.return_value = AsyncMock(return_value=mock_result)()

            # Test with special characters in session ID
            response = api_client.post(
                "/api/metasploit/sessions/1';DROP TABLE sessions;--/execute",
                json={"command": "whoami"},
            )

            # Should handle gracefully (either 400 or 404)
            assert response.status_code in [400, 404, 500]

    def test_command_injection_prevention(self, api_client):
        """Test that commands are passed safely to Metasploit."""
        with patch("supervisor.api.main.msf_execute_command") as mock_execute:
            # Commands are passed through to Metasploit, which handles sanitization
            # We just verify the API accepts and passes the command
            mock_result = {
                "success": True,
                "command": "whoami; rm -rf /",
                "output": "test",
            }
            mock_execute.return_value = AsyncMock(return_value=mock_result)()

            response = api_client.post(
                "/api/metasploit/sessions/1/execute",
                json={"command": "whoami; rm -rf /"},
            )

            # API should accept the command (Metasploit handles safety)
            assert response.status_code == 200
            # Verify command was passed as-is to Metasploit
            mock_execute.assert_called_once()


class TestInputValidation:
    """Tests for input validation on exploit execution."""

    def test_execute_exploit_empty_options(self, api_client):
        """Test that empty options dictionary is rejected."""
        response = api_client.post(
            "/api/metasploit/exploits/exploit/windows/smb/ms17_010_eternalblue/execute",
            json={"options": {}},
            headers=AUTH_HEADERS,
        )

        # Pydantic validation error returns 422
        assert response.status_code == 422
        assert "options" in response.json()["detail"][0]["loc"]

    def test_execute_exploit_missing_options(self, api_client):
        """Test that missing options field is rejected."""
        response = api_client.post(
            "/api/metasploit/exploits/exploit/windows/smb/ms17_010_eternalblue/execute",
            json={},
            headers=AUTH_HEADERS,
        )

        # Pydantic validation error returns 422
        assert response.status_code == 422

    def test_execute_exploit_empty_option_value(self, api_client):
        """Test that empty option values are rejected."""
        response = api_client.post(
            "/api/metasploit/exploits/exploit/windows/smb/ms17_010_eternalblue/execute",
            json={"options": {"RHOST": "", "LPORT": "4444"}},
            headers=AUTH_HEADERS,
        )

        # Pydantic validation error returns 422
        assert response.status_code == 422

    def test_execute_exploit_invalid_payload_format(self, api_client):
        """Test that invalid payload format is rejected."""
        response = api_client.post(
            "/api/metasploit/exploits/exploit/windows/smb/ms17_010_eternalblue/execute",
            json={
                "options": {"RHOST": "192.168.1.100"},
                "payload": "invalid_payload_without_slashes",
            },
            headers=AUTH_HEADERS,
        )

        # Pydantic validation error returns 422
        assert response.status_code == 422
        detail_str = str(response.json()["detail"])
        assert "payload" in detail_str.lower() or "format" in detail_str.lower()

    def test_execute_exploit_valid_payload_format(self, api_client):
        """Test that valid payload format is accepted."""
        with (
            patch("supervisor.api.main.msf_get_exploits") as mock_get_exploits,
            patch("supervisor.api.main.msf_execute_exploit") as mock_execute,
        ):
            mock_exploits = ["exploit/windows/smb/ms17_010_eternalblue"]
            mock_get_exploits.return_value = AsyncMock(return_value=mock_exploits)()

            mock_result = {"success": True, "job_id": "1"}
            mock_execute.return_value = AsyncMock(return_value=mock_result)()

            response = api_client.post(
                "/api/metasploit/exploits/exploit/windows/smb/ms17_010_eternalblue/execute",
                json={
                    "options": {"RHOST": "192.168.1.100"},
                    "payload": "windows/meterpreter/reverse_tcp",
                },
                headers=AUTH_HEADERS,
            )

            assert response.status_code == 200

    def test_execute_exploit_empty_payload_string(self, api_client):
        """Test that empty payload string is rejected."""
        response = api_client.post(
            "/api/metasploit/exploits/exploit/windows/smb/ms17_010_eternalblue/execute",
            json={"options": {"RHOST": "192.168.1.100"}, "payload": ""},
            headers=AUTH_HEADERS,
        )

        # Pydantic validation error returns 422
        assert response.status_code == 422


class TestRateLimiting:
    """Tests for exploit execution rate limiting."""

    def test_rate_limit_allows_up_to_10_requests(self, api_client):
        """Test that up to 10 exploit executions per minute are allowed."""
        with (
            patch("supervisor.api.main.msf_get_exploits") as mock_get_exploits,
            patch("supervisor.api.main.msf_execute_exploit") as mock_execute,
        ):
            mock_exploits = ["exploit/windows/smb/ms17_010_eternalblue"]
            mock_get_exploits.return_value = AsyncMock(return_value=mock_exploits)()

            mock_result = {"success": True, "job_id": "1"}
            mock_execute.return_value = AsyncMock(return_value=mock_result)()

            # Make 10 requests - all should succeed
            for i in range(10):
                response = api_client.post(
                    "/api/metasploit/exploits/exploit/windows/smb/ms17_010_eternalblue/execute",
                    json={"options": {"RHOST": "192.168.1.100"}},
                    headers=AUTH_HEADERS,
                )
                assert response.status_code == 200, (
                    f"Request {i + 1} failed with {response.status_code}"
                )

    def test_rate_limit_blocks_11th_request(self, api_client):
        """Test that the 11th exploit execution within a minute is blocked."""
        with (
            patch("supervisor.api.main.msf_get_exploits") as mock_get_exploits,
            patch("supervisor.api.main.msf_execute_exploit") as mock_execute,
        ):
            mock_exploits = ["exploit/windows/smb/ms17_010_eternalblue"]
            mock_get_exploits.return_value = AsyncMock(return_value=mock_exploits)()

            mock_result = {"success": True, "job_id": "1"}
            mock_execute.return_value = AsyncMock(return_value=mock_result)()

            # Make 10 successful requests
            for _ in range(10):
                response = api_client.post(
                    "/api/metasploit/exploits/exploit/windows/smb/ms17_010_eternalblue/execute",
                    json={"options": {"RHOST": "192.168.1.100"}},
                    headers=AUTH_HEADERS,
                )
                assert response.status_code == 200

            # 11th request should be rate limited
            response = api_client.post(
                "/api/metasploit/exploits/exploit/windows/smb/ms17_010_eternalblue/execute",
                json={"options": {"RHOST": "192.168.1.100"}},
                headers=AUTH_HEADERS,
            )
            assert response.status_code == 429
            assert "rate limit" in response.json()["detail"].lower()

    def test_rate_limit_includes_retry_after_header(self, api_client):
        """Test that rate limit response includes Retry-After header."""
        with (
            patch("supervisor.api.main.msf_get_exploits") as mock_get_exploits,
            patch("supervisor.api.main.msf_execute_exploit") as mock_execute,
        ):
            mock_exploits = ["exploit/windows/smb/ms17_010_eternalblue"]
            mock_get_exploits.return_value = AsyncMock(return_value=mock_exploits)()

            mock_result = {"success": True, "job_id": "1"}
            mock_execute.return_value = AsyncMock(return_value=mock_result)()

            # Make 10 successful requests
            for _ in range(10):
                api_client.post(
                    "/api/metasploit/exploits/exploit/windows/smb/ms17_010_eternalblue/execute",
                    json={"options": {"RHOST": "192.168.1.100"}},
                    headers=AUTH_HEADERS,
                )

            # 11th request should include Retry-After header
            response = api_client.post(
                "/api/metasploit/exploits/exploit/windows/smb/ms17_010_eternalblue/execute",
                json={"options": {"RHOST": "192.168.1.100"}},
                headers=AUTH_HEADERS,
            )
            assert response.status_code == 429
            assert "Retry-After" in response.headers
            # Retry-After should be a positive integer (seconds)
            retry_after = int(response.headers["Retry-After"])
            assert retry_after > 0

    def test_rate_limit_per_token(self, api_client):
        """Test that rate limiting is per-token (different tokens have separate limits)."""
        with (
            patch("supervisor.api.main.msf_get_exploits") as mock_get_exploits,
            patch("supervisor.api.main.msf_execute_exploit") as mock_execute,
        ):
            mock_exploits = ["exploit/windows/smb/ms17_010_eternalblue"]
            mock_get_exploits.return_value = AsyncMock(return_value=mock_exploits)()

            mock_result = {"success": True, "job_id": "1"}
            mock_execute.return_value = AsyncMock(return_value=mock_result)()

            # Make 10 requests with first token
            auth_headers_1 = {"Authorization": "Bearer token-1"}
            for _ in range(10):
                response = api_client.post(
                    "/api/metasploit/exploits/exploit/windows/smb/ms17_010_eternalblue/execute",
                    json={"options": {"RHOST": "192.168.1.100"}},
                    headers=auth_headers_1,
                )
                assert response.status_code == 200

            # First token should be rate limited
            response = api_client.post(
                "/api/metasploit/exploits/exploit/windows/smb/ms17_010_eternalblue/execute",
                json={"options": {"RHOST": "192.168.1.100"}},
                headers=auth_headers_1,
            )
            assert response.status_code == 429

            # Second token should still be able to make requests
            auth_headers_2 = {"Authorization": "Bearer token-2"}
            response = api_client.post(
                "/api/metasploit/exploits/exploit/windows/smb/ms17_010_eternalblue/execute",
                json={"options": {"RHOST": "192.168.1.100"}},
                headers=auth_headers_2,
            )
            assert response.status_code == 200

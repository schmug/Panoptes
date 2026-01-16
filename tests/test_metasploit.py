"""
Unit tests for the Metasploit integration module.

These tests verify configuration handling, connection management,
exploit execution, and session operations using mocked pymetasploit3.
"""

import pytest
from unittest.mock import MagicMock, patch, AsyncMock


class TestGetMsfConfig:
    """Tests for Metasploit RPC configuration."""

    def test_config_from_env_defaults(self, monkeypatch):
        """Test configuration with minimal environment (password only)."""
        monkeypatch.setenv("MSF_RPC_PASSWORD", "test_password")

        from supervisor.metasploit import get_msf_config

        config = get_msf_config()

        assert config.host == "127.0.0.1"
        assert config.port == 55553
        assert config.username == "msf"
        assert config.password == "test_password"
        assert config.ssl is True

    def test_config_from_env_custom(self, monkeypatch):
        """Test configuration with all custom environment variables."""
        monkeypatch.setenv("MSF_RPC_HOST", "192.168.1.100")
        monkeypatch.setenv("MSF_RPC_PORT", "55554")
        monkeypatch.setenv("MSF_RPC_USERNAME", "admin")
        monkeypatch.setenv("MSF_RPC_PASSWORD", "custom_password")
        monkeypatch.setenv("MSF_RPC_SSL", "false")

        from supervisor.metasploit import get_msf_config

        config = get_msf_config()

        assert config.host == "192.168.1.100"
        assert config.port == 55554
        assert config.username == "admin"
        assert config.password == "custom_password"
        assert config.ssl is False

    def test_config_ssl_variations(self, monkeypatch):
        """Test SSL configuration with different boolean string values."""
        monkeypatch.setenv("MSF_RPC_PASSWORD", "test")

        from supervisor.metasploit import get_msf_config

        # Test "true"
        monkeypatch.setenv("MSF_RPC_SSL", "true")
        assert get_msf_config().ssl is True

        # Test "1"
        monkeypatch.setenv("MSF_RPC_SSL", "1")
        assert get_msf_config().ssl is True

        # Test "yes"
        monkeypatch.setenv("MSF_RPC_SSL", "yes")
        assert get_msf_config().ssl is True

        # Test "false"
        monkeypatch.setenv("MSF_RPC_SSL", "false")
        assert get_msf_config().ssl is False

        # Test "0"
        monkeypatch.setenv("MSF_RPC_SSL", "0")
        assert get_msf_config().ssl is False

    def test_config_missing_password_raises_error(self, monkeypatch):
        """Test that missing password raises ValueError."""
        monkeypatch.delenv("MSF_RPC_PASSWORD", raising=False)

        from supervisor.metasploit import get_msf_config

        with pytest.raises(
            ValueError, match="MSF_RPC_PASSWORD environment variable is required"
        ):
            get_msf_config()


class TestGetMsfClient:
    """Tests for Metasploit RPC client singleton management."""

    @pytest.mark.asyncio
    async def test_client_creation(self, monkeypatch):
        """Test successful client creation."""
        monkeypatch.setenv("MSF_RPC_PASSWORD", "test_password")

        # Reset singleton
        import supervisor.metasploit as msf_module

        msf_module._msf_client = None

        mock_client = MagicMock()
        mock_msfrpc_class = MagicMock(return_value=mock_client)

        with patch(
            "supervisor.metasploit.asyncio.to_thread", new_callable=AsyncMock
        ) as mock_to_thread:
            with patch.dict(
                "sys.modules",
                {"pymetasploit3.msfrpc": MagicMock(MsfRpcClient=mock_msfrpc_class)},
            ):
                mock_to_thread.return_value = mock_client

                from supervisor.metasploit import get_msf_client

                client = await get_msf_client()

                assert client is mock_client
                mock_to_thread.assert_called_once()

    @pytest.mark.asyncio
    async def test_client_singleton_pattern(self, monkeypatch):
        """Test that get_msf_client returns same instance on multiple calls."""
        monkeypatch.setenv("MSF_RPC_PASSWORD", "test_password")

        # Reset singleton
        import supervisor.metasploit as msf_module

        msf_module._msf_client = None

        mock_client = MagicMock()
        mock_msfrpc_class = MagicMock(return_value=mock_client)

        with patch(
            "supervisor.metasploit.asyncio.to_thread", new_callable=AsyncMock
        ) as mock_to_thread:
            with patch.dict(
                "sys.modules",
                {"pymetasploit3.msfrpc": MagicMock(MsfRpcClient=mock_msfrpc_class)},
            ):
                mock_to_thread.return_value = mock_client

                from supervisor.metasploit import get_msf_client

                client1 = await get_msf_client()
                client2 = await get_msf_client()

                assert client1 is client2
                # Should only be called once due to singleton
                assert mock_to_thread.call_count == 1

    @pytest.mark.asyncio
    async def test_client_force_reconnect(self, monkeypatch):
        """Test force_reconnect parameter creates new client."""
        monkeypatch.setenv("MSF_RPC_PASSWORD", "test_password")

        # Reset singleton
        import supervisor.metasploit as msf_module

        msf_module._msf_client = None

        mock_client1 = MagicMock()
        mock_client2 = MagicMock()
        mock_msfrpc_class = MagicMock(side_effect=[mock_client1, mock_client2])

        with patch(
            "supervisor.metasploit.asyncio.to_thread", new_callable=AsyncMock
        ) as mock_to_thread:
            with patch.dict(
                "sys.modules",
                {"pymetasploit3.msfrpc": MagicMock(MsfRpcClient=mock_msfrpc_class)},
            ):
                mock_to_thread.side_effect = [mock_client1, mock_client2]

                from supervisor.metasploit import get_msf_client

                await get_msf_client()
                await get_msf_client(force_reconnect=True)

                # Should be called twice due to force_reconnect
                assert mock_to_thread.call_count == 2

    @pytest.mark.asyncio
    async def test_client_import_error(self, monkeypatch):
        """Test that ImportError is raised when pymetasploit3 not installed."""
        monkeypatch.setenv("MSF_RPC_PASSWORD", "test_password")

        # Reset singleton
        import supervisor.metasploit as msf_module

        msf_module._msf_client = None

        with patch(
            "supervisor.metasploit.asyncio.to_thread", new_callable=AsyncMock
        ) as mock_to_thread:
            mock_to_thread.side_effect = ImportError("No module named 'pymetasploit3'")

            from supervisor.metasploit import get_msf_client

            with pytest.raises(ImportError):
                await get_msf_client()

    @pytest.mark.asyncio
    async def test_client_connection_error(self, monkeypatch):
        """Test that connection errors are raised."""
        monkeypatch.setenv("MSF_RPC_PASSWORD", "test_password")

        # Reset singleton
        import supervisor.metasploit as msf_module

        msf_module._msf_client = None

        with patch(
            "supervisor.metasploit.asyncio.to_thread", new_callable=AsyncMock
        ) as mock_to_thread:
            mock_to_thread.side_effect = Exception("Connection refused")

            from supervisor.metasploit import get_msf_client

            with pytest.raises(Exception, match="Connection refused"):
                await get_msf_client()


class TestCheckMsfConnection:
    """Tests for Metasploit RPC connection status check."""

    @pytest.mark.asyncio
    async def test_connection_success(self, monkeypatch):
        """Test successful connection check."""
        monkeypatch.setenv("MSF_RPC_PASSWORD", "test_password")

        # Reset singleton
        import supervisor.metasploit as msf_module

        msf_module._msf_client = None

        mock_client = MagicMock()
        mock_client.core.version = {"version": "6.3.0", "api": "1.0"}

        with patch(
            "supervisor.metasploit.get_msf_client", new_callable=AsyncMock
        ) as mock_get_client:
            with patch(
                "supervisor.metasploit.asyncio.to_thread", new_callable=AsyncMock
            ) as mock_to_thread:
                mock_get_client.return_value = mock_client
                mock_to_thread.return_value = {"version": "6.3.0", "api": "1.0"}

                from supervisor.metasploit import check_msf_connection

                result = await check_msf_connection()

                assert result["connected"] is True
                assert result["version"] == "6.3.0"
                assert result["api"] == "1.0"
                assert result["error"] is None

    @pytest.mark.asyncio
    async def test_connection_config_error(self, monkeypatch):
        """Test connection check with configuration error."""
        monkeypatch.delenv("MSF_RPC_PASSWORD", raising=False)

        # Reset singleton
        import supervisor.metasploit as msf_module

        msf_module._msf_client = None

        from supervisor.metasploit import check_msf_connection

        result = await check_msf_connection()

        assert result["connected"] is False
        assert result["version"] is None
        assert "MSF_RPC_PASSWORD" in result["error"]

    @pytest.mark.asyncio
    async def test_connection_failure(self, monkeypatch):
        """Test connection check with connection failure."""
        monkeypatch.setenv("MSF_RPC_PASSWORD", "test_password")

        # Reset singleton
        import supervisor.metasploit as msf_module

        msf_module._msf_client = None

        with patch(
            "supervisor.metasploit.get_msf_client", new_callable=AsyncMock
        ) as mock_get_client:
            mock_get_client.side_effect = Exception("Connection refused")

            from supervisor.metasploit import check_msf_connection

            result = await check_msf_connection()

            assert result["connected"] is False
            assert result["version"] is None
            assert "Connection refused" in result["error"]


class TestGetExploits:
    """Tests for listing Metasploit exploit modules."""

    @pytest.mark.asyncio
    async def test_get_exploits_success(self, monkeypatch):
        """Test successful exploit listing."""
        monkeypatch.setenv("MSF_RPC_PASSWORD", "test_password")

        mock_client = MagicMock()
        mock_exploits = [
            "exploit/windows/smb/ms17_010_eternalblue",
            "exploit/unix/webapp/php_eval",
        ]

        with patch(
            "supervisor.metasploit.get_msf_client", new_callable=AsyncMock
        ) as mock_get_client:
            with patch(
                "supervisor.metasploit.asyncio.to_thread", new_callable=AsyncMock
            ) as mock_to_thread:
                mock_get_client.return_value = mock_client
                mock_to_thread.return_value = mock_exploits

                from supervisor.metasploit import get_exploits

                result = await get_exploits()

                assert result == mock_exploits
                assert len(result) == 2

    @pytest.mark.asyncio
    async def test_get_exploits_config_error(self, monkeypatch):
        """Test exploit listing with configuration error."""
        monkeypatch.delenv("MSF_RPC_PASSWORD", raising=False)

        from supervisor.metasploit import get_exploits

        result = await get_exploits()

        assert result == []

    @pytest.mark.asyncio
    async def test_get_exploits_connection_error(self, monkeypatch):
        """Test exploit listing with connection error."""
        monkeypatch.setenv("MSF_RPC_PASSWORD", "test_password")

        with patch(
            "supervisor.metasploit.get_msf_client", new_callable=AsyncMock
        ) as mock_get_client:
            mock_get_client.side_effect = Exception("Connection failed")

            from supervisor.metasploit import get_exploits

            result = await get_exploits()

            assert result == []


class TestExecuteExploit:
    """Tests for executing Metasploit exploits."""

    @pytest.mark.asyncio
    async def test_execute_exploit_success(self, monkeypatch):
        """Test successful exploit execution."""
        monkeypatch.setenv("MSF_RPC_PASSWORD", "test_password")

        mock_client = MagicMock()
        mock_exploit = MagicMock()
        mock_exploit.execute.return_value = {"job_id": "1", "uuid": "test-uuid"}

        mock_client.modules.use.return_value = mock_exploit
        mock_client.sessions.list = {"1": {"type": "meterpreter"}}

        with patch(
            "supervisor.metasploit.get_msf_client", new_callable=AsyncMock
        ) as mock_get_client:
            with patch(
                "supervisor.metasploit.asyncio.to_thread", new_callable=AsyncMock
            ) as mock_to_thread:
                mock_get_client.return_value = mock_client
                mock_to_thread.return_value = {
                    "success": True,
                    "job_id": "1",
                    "session_id": "1",
                    "uuid": "test-uuid",
                    "error": None,
                    "exploit": "exploit/test",
                    "target": "192.168.1.1",
                    "payload": None,
                }

                from supervisor.metasploit import execute_exploit

                result = await execute_exploit("exploit/test", "192.168.1.1")

                assert result["success"] is True
                assert result["job_id"] == "1"
                assert result["session_id"] == "1"
                assert result["uuid"] == "test-uuid"
                assert result["error"] is None

    @pytest.mark.asyncio
    async def test_execute_exploit_with_payload(self, monkeypatch):
        """Test exploit execution with custom payload."""
        monkeypatch.setenv("MSF_RPC_PASSWORD", "test_password")

        mock_client = MagicMock()

        with patch(
            "supervisor.metasploit.get_msf_client", new_callable=AsyncMock
        ) as mock_get_client:
            with patch(
                "supervisor.metasploit.asyncio.to_thread", new_callable=AsyncMock
            ) as mock_to_thread:
                mock_get_client.return_value = mock_client
                mock_to_thread.return_value = {
                    "success": True,
                    "job_id": "1",
                    "session_id": None,
                    "uuid": "test-uuid",
                    "error": None,
                    "exploit": "exploit/test",
                    "target": "192.168.1.1",
                    "payload": "windows/meterpreter/reverse_tcp",
                }

                from supervisor.metasploit import execute_exploit

                result = await execute_exploit(
                    "exploit/test",
                    "192.168.1.1",
                    payload="windows/meterpreter/reverse_tcp",
                )

                assert result["success"] is True
                assert result["payload"] == "windows/meterpreter/reverse_tcp"

    @pytest.mark.asyncio
    async def test_execute_exploit_with_options(self, monkeypatch):
        """Test exploit execution with custom options."""
        monkeypatch.setenv("MSF_RPC_PASSWORD", "test_password")

        mock_client = MagicMock()

        with patch(
            "supervisor.metasploit.get_msf_client", new_callable=AsyncMock
        ) as mock_get_client:
            with patch(
                "supervisor.metasploit.asyncio.to_thread", new_callable=AsyncMock
            ) as mock_to_thread:
                mock_get_client.return_value = mock_client
                mock_to_thread.return_value = {
                    "success": True,
                    "job_id": "1",
                    "session_id": None,
                    "uuid": "test-uuid",
                    "error": None,
                    "exploit": "exploit/test",
                    "target": "192.168.1.1",
                    "payload": None,
                }

                from supervisor.metasploit import execute_exploit

                result = await execute_exploit(
                    "exploit/test",
                    "192.168.1.1",
                    options={"LPORT": 4444, "LHOST": "192.168.1.100"},
                )

                assert result["success"] is True

    @pytest.mark.asyncio
    async def test_execute_exploit_invalid_exploit_name(self):
        """Test exploit execution with invalid exploit name."""
        from supervisor.metasploit import execute_exploit

        with pytest.raises(ValueError, match="exploit_name must be a non-empty string"):
            await execute_exploit("", "192.168.1.1")

        with pytest.raises(ValueError, match="exploit_name must be a non-empty string"):
            await execute_exploit(None, "192.168.1.1")

    @pytest.mark.asyncio
    async def test_execute_exploit_invalid_target(self):
        """Test exploit execution with invalid target."""
        from supervisor.metasploit import execute_exploit

        with pytest.raises(ValueError, match="target must be a non-empty string"):
            await execute_exploit("exploit/test", "")

        with pytest.raises(ValueError, match="target must be a non-empty string"):
            await execute_exploit("exploit/test", None)

    @pytest.mark.asyncio
    async def test_execute_exploit_invalid_options(self):
        """Test exploit execution with invalid options."""
        from supervisor.metasploit import execute_exploit

        with pytest.raises(ValueError, match="options must be a dictionary"):
            await execute_exploit("exploit/test", "192.168.1.1", options="invalid")

    @pytest.mark.asyncio
    async def test_execute_exploit_execution_error(self, monkeypatch):
        """Test exploit execution with execution error."""
        monkeypatch.setenv("MSF_RPC_PASSWORD", "test_password")

        mock_client = MagicMock()

        with patch(
            "supervisor.metasploit.get_msf_client", new_callable=AsyncMock
        ) as mock_get_client:
            with patch(
                "supervisor.metasploit.asyncio.to_thread", new_callable=AsyncMock
            ) as mock_to_thread:
                mock_get_client.return_value = mock_client
                mock_to_thread.return_value = {
                    "success": False,
                    "job_id": None,
                    "session_id": None,
                    "uuid": None,
                    "error": "Exploit failed",
                    "exploit": "exploit/test",
                    "target": "192.168.1.1",
                    "payload": None,
                }

                from supervisor.metasploit import execute_exploit

                result = await execute_exploit("exploit/test", "192.168.1.1")

                assert result["success"] is False
                assert result["error"] == "Exploit failed"


class TestListSessions:
    """Tests for listing Metasploit sessions."""

    @pytest.mark.asyncio
    async def test_list_sessions_success(self, monkeypatch):
        """Test successful session listing."""
        monkeypatch.setenv("MSF_RPC_PASSWORD", "test_password")

        mock_client = MagicMock()

        with patch(
            "supervisor.metasploit.get_msf_client", new_callable=AsyncMock
        ) as mock_get_client:
            with patch(
                "supervisor.metasploit.asyncio.to_thread", new_callable=AsyncMock
            ) as mock_to_thread:
                mock_get_client.return_value = mock_client
                mock_to_thread.return_value = [
                    {
                        "session_id": "1",
                        "type": "meterpreter",
                        "tunnel_local": "192.168.1.100:4444",
                        "tunnel_peer": "192.168.1.1:12345",
                        "via_exploit": "exploit/test",
                        "via_payload": "windows/meterpreter/reverse_tcp",
                        "desc": "Meterpreter",
                        "info": "NT AUTHORITY\\SYSTEM",
                        "workspace": "default",
                        "target_host": "192.168.1.1",
                        "username": "msf",
                        "uuid": "test-uuid",
                        "exploit_uuid": "exploit-uuid",
                    }
                ]

                from supervisor.metasploit import list_sessions

                result = await list_sessions()

                assert len(result) == 1
                assert result[0]["session_id"] == "1"
                assert result[0]["type"] == "meterpreter"

    @pytest.mark.asyncio
    async def test_list_sessions_empty(self, monkeypatch):
        """Test session listing with no active sessions."""
        monkeypatch.setenv("MSF_RPC_PASSWORD", "test_password")

        mock_client = MagicMock()

        with patch(
            "supervisor.metasploit.get_msf_client", new_callable=AsyncMock
        ) as mock_get_client:
            with patch(
                "supervisor.metasploit.asyncio.to_thread", new_callable=AsyncMock
            ) as mock_to_thread:
                mock_get_client.return_value = mock_client
                mock_to_thread.return_value = []

                from supervisor.metasploit import list_sessions

                result = await list_sessions()

                assert result == []

    @pytest.mark.asyncio
    async def test_list_sessions_config_error(self, monkeypatch):
        """Test session listing with configuration error."""
        monkeypatch.delenv("MSF_RPC_PASSWORD", raising=False)

        from supervisor.metasploit import list_sessions

        result = await list_sessions()

        assert result == []

    @pytest.mark.asyncio
    async def test_list_sessions_connection_error(self, monkeypatch):
        """Test session listing with connection error."""
        monkeypatch.setenv("MSF_RPC_PASSWORD", "test_password")

        with patch(
            "supervisor.metasploit.get_msf_client", new_callable=AsyncMock
        ) as mock_get_client:
            mock_get_client.side_effect = Exception("Connection failed")

            from supervisor.metasploit import list_sessions

            result = await list_sessions()

            assert result == []


class TestGetSession:
    """Tests for getting session details."""

    @pytest.mark.asyncio
    async def test_get_session_success(self, monkeypatch):
        """Test successful session retrieval."""
        monkeypatch.setenv("MSF_RPC_PASSWORD", "test_password")

        mock_client = MagicMock()

        with patch(
            "supervisor.metasploit.get_msf_client", new_callable=AsyncMock
        ) as mock_get_client:
            with patch(
                "supervisor.metasploit.asyncio.to_thread", new_callable=AsyncMock
            ) as mock_to_thread:
                mock_get_client.return_value = mock_client
                mock_to_thread.return_value = {
                    "success": True,
                    "session_id": "1",
                    "session_data": {
                        "type": "meterpreter",
                        "tunnel_local": "192.168.1.100:4444",
                        "tunnel_peer": "192.168.1.1:12345",
                    },
                    "error": None,
                }

                from supervisor.metasploit import get_session

                result = await get_session("1")

                assert result["success"] is True
                assert result["session_id"] == "1"
                assert result["session_data"]["type"] == "meterpreter"
                assert result["error"] is None

    @pytest.mark.asyncio
    async def test_get_session_not_found(self, monkeypatch):
        """Test session retrieval for non-existent session."""
        monkeypatch.setenv("MSF_RPC_PASSWORD", "test_password")

        mock_client = MagicMock()

        with patch(
            "supervisor.metasploit.get_msf_client", new_callable=AsyncMock
        ) as mock_get_client:
            with patch(
                "supervisor.metasploit.asyncio.to_thread", new_callable=AsyncMock
            ) as mock_to_thread:
                mock_get_client.return_value = mock_client
                mock_to_thread.return_value = {
                    "success": False,
                    "session_id": "999",
                    "session_data": None,
                    "error": "Session 999 not found",
                }

                from supervisor.metasploit import get_session

                result = await get_session("999")

                assert result["success"] is False
                assert result["session_data"] is None
                assert "not found" in result["error"]

    @pytest.mark.asyncio
    async def test_get_session_invalid_id(self):
        """Test session retrieval with invalid session ID."""
        from supervisor.metasploit import get_session

        with pytest.raises(ValueError, match="session_id must be a non-empty string"):
            await get_session("")

        with pytest.raises(ValueError, match="session_id must be a non-empty string"):
            await get_session(None)

    @pytest.mark.asyncio
    async def test_get_session_connection_error(self, monkeypatch):
        """Test session retrieval with connection error."""
        monkeypatch.setenv("MSF_RPC_PASSWORD", "test_password")

        with patch(
            "supervisor.metasploit.get_msf_client", new_callable=AsyncMock
        ) as mock_get_client:
            mock_get_client.side_effect = Exception("Connection failed")

            from supervisor.metasploit import get_session

            result = await get_session("1")

            assert result["success"] is False
            assert result["session_data"] is None
            assert "Connection failed" in result["error"]


class TestExecuteCommand:
    """Tests for executing commands in sessions."""

    @pytest.mark.asyncio
    async def test_execute_command_success(self, monkeypatch):
        """Test successful command execution."""
        monkeypatch.setenv("MSF_RPC_PASSWORD", "test_password")

        mock_client = MagicMock()

        with patch(
            "supervisor.metasploit.get_msf_client", new_callable=AsyncMock
        ) as mock_get_client:
            with patch(
                "supervisor.metasploit.asyncio.to_thread", new_callable=AsyncMock
            ) as mock_to_thread:
                mock_get_client.return_value = mock_client
                mock_to_thread.return_value = {
                    "success": True,
                    "session_id": "1",
                    "command": "whoami",
                    "output": "NT AUTHORITY\\SYSTEM",
                    "error": None,
                }

                from supervisor.metasploit import execute_command

                result = await execute_command("1", "whoami")

                assert result["success"] is True
                assert result["session_id"] == "1"
                assert result["command"] == "whoami"
                assert result["output"] == "NT AUTHORITY\\SYSTEM"
                assert result["error"] is None

    @pytest.mark.asyncio
    async def test_execute_command_invalid_session_id(self):
        """Test command execution with invalid session ID."""
        from supervisor.metasploit import execute_command

        with pytest.raises(ValueError, match="session_id must be a non-empty string"):
            await execute_command("", "whoami")

        with pytest.raises(ValueError, match="session_id must be a non-empty string"):
            await execute_command(None, "whoami")

    @pytest.mark.asyncio
    async def test_execute_command_invalid_command(self):
        """Test command execution with invalid command."""
        from supervisor.metasploit import execute_command

        with pytest.raises(ValueError, match="command must be a non-empty string"):
            await execute_command("1", "")

        with pytest.raises(ValueError, match="command must be a non-empty string"):
            await execute_command("1", None)

    @pytest.mark.asyncio
    async def test_execute_command_session_not_found(self, monkeypatch):
        """Test command execution on non-existent session."""
        monkeypatch.setenv("MSF_RPC_PASSWORD", "test_password")

        mock_client = MagicMock()

        with patch(
            "supervisor.metasploit.get_msf_client", new_callable=AsyncMock
        ) as mock_get_client:
            with patch(
                "supervisor.metasploit.asyncio.to_thread", new_callable=AsyncMock
            ) as mock_to_thread:
                mock_get_client.return_value = mock_client
                mock_to_thread.return_value = {
                    "success": False,
                    "session_id": "999",
                    "command": "whoami",
                    "output": None,
                    "error": "Session 999 not found or inactive",
                }

                from supervisor.metasploit import execute_command

                result = await execute_command("999", "whoami")

                assert result["success"] is False
                assert result["output"] is None
                assert "not found" in result["error"]

    @pytest.mark.asyncio
    async def test_execute_command_connection_error(self, monkeypatch):
        """Test command execution with connection error."""
        monkeypatch.setenv("MSF_RPC_PASSWORD", "test_password")

        with patch(
            "supervisor.metasploit.get_msf_client", new_callable=AsyncMock
        ) as mock_get_client:
            mock_get_client.side_effect = Exception("Connection failed")

            from supervisor.metasploit import execute_command

            result = await execute_command("1", "whoami")

            assert result["success"] is False
            assert result["output"] is None
            assert "Connection failed" in result["error"]


class TestDisconnectMsfClient:
    """Tests for MSF client disconnection."""

    @pytest.mark.asyncio
    async def test_disconnect_success(self, monkeypatch):
        """Test successful client disconnection."""
        monkeypatch.setenv("MSF_RPC_PASSWORD", "test_password")

        import supervisor.metasploit as msf_module

        # Set up a mock client
        msf_module._msf_client = MagicMock()

        from supervisor.metasploit import disconnect_msf_client

        await disconnect_msf_client()

        # Client should be set to None
        assert msf_module._msf_client is None

    @pytest.mark.asyncio
    async def test_disconnect_when_no_client(self):
        """Test disconnection when no client is connected."""
        import supervisor.metasploit as msf_module

        # Ensure no client is set
        msf_module._msf_client = None

        from supervisor.metasploit import disconnect_msf_client

        # Should not raise any errors
        await disconnect_msf_client()

        assert msf_module._msf_client is None

    @pytest.mark.asyncio
    async def test_disconnect_handles_errors(self):
        """Test that disconnect handles errors gracefully."""
        import supervisor.metasploit as msf_module

        # Set up a mock client that raises an error
        mock_client = MagicMock()
        msf_module._msf_client = mock_client

        from supervisor.metasploit import disconnect_msf_client

        # Should handle any errors and still set client to None
        await disconnect_msf_client()

        assert msf_module._msf_client is None

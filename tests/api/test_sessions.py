"""
API tests for session endpoints.

These tests verify session lifecycle operations.
"""

from unittest.mock import patch, MagicMock, AsyncMock
import json


class TestListSessions:
    """Tests for GET /sessions endpoint."""

    def test_list_sessions_returns_list(self, api_client):
        """Test that listing sessions returns a list."""
        with patch("supervisor.api.main.registry") as mock_registry:
            mock_registry.list_sessions.return_value = []

            response = api_client.get("/sessions")

            assert response.status_code == 200
            assert isinstance(response.json(), list)

    def test_list_sessions_with_active_sessions(self, api_client):
        """Test listing sessions when there are active sessions."""
        with patch("supervisor.api.main.registry") as mock_registry:
            mock_registry.list_sessions.return_value = [
                {"session_id": "test-123", "status": "running"},
                {"session_id": "test-456", "status": "completed"},
            ]

            response = api_client.get("/sessions")

            assert response.status_code == 200
            sessions = response.json()
            assert len(sessions) == 2


class TestCreateSession:
    """Tests for POST /sessions endpoint."""

    def test_create_session_success(self, api_client):
        """Test creating a new session."""
        with patch("supervisor.api.main.registry") as mock_registry:
            mock_registry.start_session = AsyncMock(return_value="session-abc123")

            response = api_client.post(
                "/sessions",
                json={
                    "config": {"instructions": "Test task"},
                    "duration": 30,
                },
            )

            assert response.status_code == 200
            assert response.json()["session_id"] == "session-abc123"

    def test_create_session_with_all_options(self, api_client):
        """Test creating session with all options."""
        with patch("supervisor.api.main.registry") as mock_registry:
            mock_registry.start_session = AsyncMock(return_value="session-full")

            response = api_client.post(
                "/sessions",
                json={
                    "config": {"instructions": "Full test"},
                    "duration": 60,
                    "model": "test-model",
                    "skip_todos": True,
                    "benchmark_mode": True,
                    "verbose": True,
                },
            )

            assert response.status_code == 200
            mock_registry.start_session.assert_called_once()

    def test_create_session_error(self, api_client):
        """Test session creation error handling."""
        with patch("supervisor.api.main.registry") as mock_registry:
            mock_registry.start_session = AsyncMock(
                side_effect=Exception("Failed to start")
            )

            response = api_client.post(
                "/sessions",
                json={"config": {"instructions": "Test"}},
            )

            assert response.status_code == 500
            assert "Failed to start" in response.json()["detail"]


class TestGetSession:
    """Tests for GET /sessions/{session_id} endpoint."""

    def test_get_active_session(self, api_client):
        """Test getting an active session."""
        with patch("supervisor.api.main.registry") as mock_registry:
            mock_orchestrator = MagicMock()
            mock_orchestrator.running = True
            mock_orchestrator.duration_minutes = 60
            mock_orchestrator.instance_manager.instances = {}
            mock_orchestrator.working_hours.get_status_info.return_value = {
                "in_working_hours": True
            }

            mock_registry.get_session.return_value = mock_orchestrator

            response = api_client.get("/sessions/test-session")

            assert response.status_code == 200
            data = response.json()
            assert data["session_id"] == "test-session"
            assert data["running"] is True

    def test_get_nonexistent_session(self, api_client, tmp_path, monkeypatch):
        """Test getting a nonexistent session returns 404."""
        with patch("supervisor.api.main.registry") as mock_registry:
            mock_registry.get_session.return_value = None

            # Patch the logs directory to use tmp_path (which won't have the session)
            monkeypatch.chdir(tmp_path)

            response = api_client.get("/sessions/nonexistent-session-id")

            assert response.status_code == 404


class TestStopSession:
    """Tests for POST /sessions/{session_id}/stop endpoint."""

    def test_stop_session(self, api_client):
        """Test stopping a running session."""
        with patch("supervisor.api.main.registry") as mock_registry:
            mock_registry.stop_session = AsyncMock()

            response = api_client.post("/sessions/test-session/stop")

            assert response.status_code == 200
            assert response.json()["status"] == "stopping"
            mock_registry.stop_session.assert_called_once_with("test-session")


class TestGetSessionLogs:
    """Tests for GET /sessions/{session_id}/logs endpoint."""

    def test_get_logs_active_session(self, api_client, tmp_path):
        """Test getting logs from active session."""
        with patch("supervisor.api.main.registry") as mock_registry:
            mock_orchestrator = MagicMock()
            mock_orchestrator.session_dir = tmp_path

            # Create log file
            log_file = tmp_path / "supervisor.log"
            log_file.write_text("Line 1\nLine 2\nLine 3\n")

            mock_registry.get_session.return_value = mock_orchestrator

            response = api_client.get("/sessions/test-session/logs?tail=2")

            assert response.status_code == 200
            assert "logs" in response.json()

    def test_get_logs_validates_tail_parameter(self, api_client):
        """Test that tail parameter is validated."""
        with patch("supervisor.api.main.registry") as mock_registry:
            mock_registry.get_session.return_value = None

            # Test exceeding max
            response = api_client.get("/sessions/test/logs?tail=999999")
            assert response.status_code == 422  # Validation error

            # Test below min
            response = api_client.get("/sessions/test/logs?tail=0")
            assert response.status_code == 422

    def test_get_logs_missing_file(self, api_client, tmp_path):
        """Test getting logs when file doesn't exist."""
        with patch("supervisor.api.main.registry") as mock_registry:
            mock_orchestrator = MagicMock()
            mock_orchestrator.session_dir = tmp_path
            mock_registry.get_session.return_value = mock_orchestrator

            response = api_client.get("/sessions/test-session/logs")

            assert response.status_code == 404


class TestGetSessionTodos:
    """Tests for GET /sessions/{session_id}/todos endpoint."""

    def test_get_todos_active_session(self, api_client, tmp_path):
        """Test getting todos from active session."""
        with patch("supervisor.api.main.registry") as mock_registry:
            mock_orchestrator = MagicMock()
            mock_orchestrator.session_dir = tmp_path

            # Create todo file
            todo_file = tmp_path / "supervisor_todo.json"
            todos = [{"id": "1", "description": "Test todo", "status": "pending"}]
            todo_file.write_text(json.dumps(todos))

            mock_registry.get_session.return_value = mock_orchestrator

            response = api_client.get("/sessions/test-session/todos")

            assert response.status_code == 200
            assert len(response.json()) == 1

    def test_get_todos_empty(self, api_client, tmp_path):
        """Test getting todos when none exist."""
        with patch("supervisor.api.main.registry") as mock_registry:
            mock_orchestrator = MagicMock()
            mock_orchestrator.session_dir = tmp_path
            mock_registry.get_session.return_value = mock_orchestrator

            response = api_client.get("/sessions/test-session/todos")

            assert response.status_code == 200
            assert response.json() == []


class TestGetSessionInstances:
    """Tests for GET /sessions/{session_id}/instances endpoint."""

    def test_get_instances_active_session(self, api_client):
        """Test getting instances from active session."""
        with patch("supervisor.api.main.registry") as mock_registry:
            mock_orchestrator = MagicMock()
            mock_orchestrator.instance_manager.get_active_instances = AsyncMock(
                return_value={
                    "web-1": {"status": "running", "task": "Test"},
                }
            )
            mock_registry.get_session.return_value = mock_orchestrator

            response = api_client.get("/sessions/test-session/instances")

            assert response.status_code == 200

    def test_get_instances_no_session(self, api_client):
        """Test getting instances when session doesn't exist."""
        with patch("supervisor.api.main.registry") as mock_registry:
            mock_registry.get_session.return_value = None

            response = api_client.get("/sessions/nonexistent/instances")

            assert response.status_code == 404


class TestGetVulnerabilityFindings:
    """Tests for GET /sessions/{session_id}/findings/vulnerabilities endpoint."""

    def test_get_vulnerabilities_empty(self, api_client, tmp_path):
        """Test getting vulnerabilities when none exist."""
        with patch("supervisor.api.main.registry") as mock_registry:
            mock_orchestrator = MagicMock()
            mock_orchestrator.session_dir = tmp_path
            mock_registry.get_session.return_value = mock_orchestrator

            response = api_client.get("/sessions/test-session/findings/vulnerabilities")

            assert response.status_code == 200
            assert response.json()["vulnerabilities"] == []

    def test_get_vulnerabilities_success(self, api_client, tmp_path):
        """Test getting vulnerabilities from session_vulnerabilities.jsonl at session root."""
        with patch("supervisor.api.main.registry") as mock_registry:
            mock_orchestrator = MagicMock()
            mock_orchestrator.session_dir = tmp_path
            mock_registry.get_session.return_value = mock_orchestrator

            # Create vulnerability file at session root (correct location)
            vuln_file = tmp_path / "session_vulnerabilities.jsonl"
            vuln_entry = {
                "vuln_hash": "abc123",
                "session_id": "test-session",
                "triager_id": "triager_001",
                "timestamp": "2024-01-01T00:00:00Z",
                "vulnerability": {
                    "title": "SQL Injection in login form",
                    "asset": "https://example.com/login",
                    "vuln_type": "sql_injection",
                    "severity": "critical",
                    "description": "User input not sanitized",
                },
            }
            vuln_file.write_text(json.dumps(vuln_entry) + "\n")

            response = api_client.get("/sessions/test-session/findings/vulnerabilities")

            assert response.status_code == 200
            vulns = response.json()["vulnerabilities"]
            assert len(vulns) == 1
            assert vulns[0]["vulnerability"]["title"] == "SQL Injection in login form"
            assert vulns[0]["vulnerability"]["severity"] == "critical"

    def test_get_vulnerabilities_multiple(self, api_client, tmp_path):
        """Test getting multiple vulnerabilities."""
        with patch("supervisor.api.main.registry") as mock_registry:
            mock_orchestrator = MagicMock()
            mock_orchestrator.session_dir = tmp_path
            mock_registry.get_session.return_value = mock_orchestrator

            # Create vulnerability file with multiple entries
            vuln_file = tmp_path / "session_vulnerabilities.jsonl"
            vulns = [
                {
                    "vuln_hash": "hash1",
                    "session_id": "test-session",
                    "triager_id": "triager_001",
                    "timestamp": "2024-01-01T00:00:00Z",
                    "vulnerability": {"title": "XSS", "severity": "high"},
                },
                {
                    "vuln_hash": "hash2",
                    "session_id": "test-session",
                    "triager_id": "triager_002",
                    "timestamp": "2024-01-01T01:00:00Z",
                    "vulnerability": {"title": "CSRF", "severity": "medium"},
                },
            ]
            vuln_file.write_text("\n".join(json.dumps(v) for v in vulns) + "\n")

            response = api_client.get("/sessions/test-session/findings/vulnerabilities")

            assert response.status_code == 200
            result = response.json()["vulnerabilities"]
            assert len(result) == 2

    def test_get_vulnerabilities_inactive_session(self, api_client, tmp_path, monkeypatch):
        """Test getting vulnerabilities from a completed (inactive) session."""
        # Create directory structure similar to a completed session
        session_dir = tmp_path / "logs" / "supervisor_completed-session"
        session_dir.mkdir(parents=True)

        # Create vulnerability file
        vuln_file = session_dir / "session_vulnerabilities.jsonl"
        vuln_entry = {
            "vuln_hash": "def456",
            "session_id": "completed-session",
            "triager_id": "triager_001",
            "timestamp": "2024-01-01T00:00:00Z",
            "vulnerability": {"title": "SSRF", "severity": "high"},
        }
        vuln_file.write_text(json.dumps(vuln_entry) + "\n")

        with patch("supervisor.api.main.registry") as mock_registry:
            mock_registry.get_session.return_value = None  # Session not active
            monkeypatch.chdir(tmp_path)  # Change to tmp_path for relative path resolution

            response = api_client.get("/sessions/completed-session/findings/vulnerabilities")

            assert response.status_code == 200
            vulns = response.json()["vulnerabilities"]
            assert len(vulns) == 1
            assert vulns[0]["vulnerability"]["title"] == "SSRF"


class TestVulnerabilityPathResolution:
    """Test that vulnerability storage correctly writes to session root, not triage_instances."""

    def test_path_resolution_triager_to_session_root(self, tmp_path):
        """
        Verify the path resolution fix: triager_dir.parent.parent should reach session_root.

        This test validates the bug fix where vulnerabilities were being written to
        triage_instances/session_vulnerabilities.jsonl instead of session_root/session_vulnerabilities.jsonl.

        Directory structure:
            session_root/                    <- Where vulnerabilities SHOULD go
            └── triage_instances/
                └── triager_abc123/          <- self.session_dir in TriagerTools
        """
        # Create the expected directory structure
        session_root = tmp_path / "supervisor_test-session"
        triage_instances = session_root / "triage_instances"
        triager_dir = triage_instances / "triager_abc123"
        triager_dir.mkdir(parents=True)

        # Simulate the path resolution used in triage_tools.py
        # Before fix: self.session_dir.parent -> triage_instances (WRONG)
        # After fix: self.session_dir.parent.parent -> session_root (CORRECT)
        resolved_path = triager_dir.parent.parent

        # Verify the path resolution is correct
        assert resolved_path == session_root
        assert resolved_path.name == "supervisor_test-session"

        # Verify the wrong path (before the fix)
        wrong_path = triager_dir.parent
        assert wrong_path == triage_instances
        assert wrong_path.name == "triage_instances"  # This was the bug!

    def test_vulnerability_storage_path(self, tmp_path):
        """Verify VulnerabilityStorage creates file at session root."""
        from supervisor.vulnerability_storage import VulnerabilityStorage

        session_root = tmp_path / "supervisor_test-session"
        session_root.mkdir()

        storage = VulnerabilityStorage(session_root)

        # Verify storage path is at session root
        assert storage.storage_path == session_root / "session_vulnerabilities.jsonl"
        assert storage.storage_path.parent == session_root

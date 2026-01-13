"""
Tests for security fixes.
"""

from fastapi.testclient import TestClient
from supervisor.api.main import app

client = TestClient(app)

class TestSecurityFixes:
    """Tests for recent security fixes."""

    def test_path_traversal_in_session_id(self):
        """Test that session ID validation rejects path traversal attempts."""

        # Test get_session_logs with traversal
        resp = client.get("/sessions/..%2F..%2Fetc%2Fpasswd/logs")
        assert resp.status_code == 400
        assert "Path traversal detected" in resp.json()["detail"]

        # Test get_session_status with traversal
        resp = client.get("/sessions/..%2F..%2Fetc%2Fpasswd")
        assert resp.status_code == 400
        assert "Path traversal detected" in resp.json()["detail"]

    def test_path_traversal_in_instance_id(self):
        """Test that instance ID validation rejects path traversal attempts."""

        # Test get_instance_logs with traversal
        # We use a valid-looking session ID but invalid instance ID
        resp = client.get("/sessions/valid-session/instances/..%2F..%2Fetc%2Fpasswd/logs")
        assert resp.status_code == 400
        assert "Path traversal detected" in resp.json()["detail"]

        # Test terminate_instance with traversal
        resp = client.post("/sessions/valid-session/instances/..%2F..%2Fetc%2Fpasswd/terminate")
        assert resp.status_code == 400
        assert "Path traversal detected" in resp.json()["detail"]

    def test_valid_ids_pass(self):
        """Test that valid IDs are accepted (even if not found)."""
        # Should be 404 Not Found, not 400 Bad Request
        resp = client.get("/sessions/valid-session-123/logs")
        assert resp.status_code == 404
        assert "Log file not found" in resp.json()["detail"] or "Session not found" in resp.json()["detail"]

        resp = client.get("/sessions/valid-session/instances/valid-instance/logs")
        assert resp.status_code == 404

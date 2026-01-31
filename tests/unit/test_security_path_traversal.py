
from fastapi.testclient import TestClient
from unittest.mock import patch
import asyncio

# Import app.
from supervisor.api.main import app

client = TestClient(app)

def test_delete_session_invalid_id():
    """Test that invalid characters in session_id are rejected."""
    # @ is not allowed
    response = client.delete("/sessions/invalid@id")
    assert response.status_code == 400
    assert "Invalid identifier format" in response.json()["detail"]

    # Space is not allowed (encoded or not, if it reaches the handler)
    response = client.delete("/sessions/invalid%20id")
    assert response.status_code == 400
    assert "Invalid identifier format" in response.json()["detail"]

def test_get_instance_logs_invalid_id():
    """Test that invalid characters in instance_id are rejected."""
    # instance_id with @
    response = client.get("/sessions/valid-session/instances/invalid@instance/logs")
    assert response.status_code == 400
    assert "Invalid identifier format" in response.json()["detail"]

def test_valid_session_id():
    """Test that a valid session_id is accepted (passed to registry)."""
    with patch("supervisor.api.routers.sessions.registry") as mock_registry:
        # Mock get_session to return None (session not found in memory)
        mock_registry.get_session.return_value = None

        # Mock stop_session to return a completed Future
        f = asyncio.Future()
        f.set_result(None)
        mock_registry.stop_session.return_value = f

        # We also need to mock Path.exists to avoid actual file system checks
        with patch("supervisor.api.routers.sessions.Path.exists", return_value=False):
            # It should return 404 Not Found, NOT 400 Bad Request
            response = client.get("/sessions/valid_session_123")
            assert response.status_code == 404

            response = client.delete("/sessions/valid_session_123")
            assert response.status_code == 404

def test_valid_instance_id():
    """Test that a valid instance_id is accepted."""
    with patch("supervisor.api.routers.instances.registry") as mock_registry:
        mock_registry.get_session.return_value = None

        with patch("supervisor.api.routers.instances.Path.exists", return_value=False):
            # Should return 404 Session Not Found
            response = client.get("/sessions/valid-session/instances/valid-instance/logs")
            assert response.status_code == 404

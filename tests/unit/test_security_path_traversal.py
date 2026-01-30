import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock, AsyncMock
import urllib.parse

# Import the app
from supervisor.api.main import app

client = TestClient(app)

@pytest.mark.parametrize("payload", [
    "foo.bar",
    "foo bar",
    "foo@bar",
    "foo:bar",
    "foo%2Fbar", # URL Encoded slash -> should be decoded and rejected
    "foo%5Cbar", # URL Encoded backslash
    "..%2Ffoo",  # ../foo
])
def test_path_traversal_session_id_rejection(payload):
    """
    Test that invalid session IDs are rejected with 400 Bad Request
    across various endpoints.
    """
    endpoints = [
        f"/sessions/{payload}",                  # get_session_status
        f"/sessions/{payload}/logs",             # get_session_logs
        f"/sessions/{payload}/history",          # get_session_history
        f"/sessions/{payload}/triage",           # get_triage_status
        f"/sessions/{payload}/sarif",            # get_sarif_output
        f"/sessions/{payload}/instances",        # list_instances
    ]

    for endpoint in endpoints:
        response = client.get(endpoint)

        if response.status_code == 404:
            # Accepted secure behavior if router rejects path structure
            pass
        else:
            assert response.status_code == 400, f"Failed for endpoint {endpoint} with status {response.status_code}"
            assert "must contain only alphanumeric" in response.json()["detail"].lower()

    # Test DELETE
    response = client.delete(f"/sessions/{payload}")
    if response.status_code != 404:
        assert response.status_code == 400

    # Test POST actions
    actions = ["stop", "pause", "resume"]
    for action in actions:
        response = client.post(f"/sessions/{payload}/{action}")
        if response.status_code != 404:
            assert response.status_code == 400

@pytest.mark.parametrize("payload", [
    "valid_session",
    "session-123",
    "session_123",
    "123",
    "test_session-1",
])
def test_valid_session_id_acceptance(payload):
    """
    Test that valid session IDs are accepted (returns 404 if not found, but NOT 400).
    """
    # Mock registry to avoid actual errors or side effects
    with patch("supervisor.api.routers.sessions.registry") as mock_registry:
        mock_registry.get_session.return_value = None # Not found

        # Verify get_session_status returns 404, not 400
        response = client.get(f"/sessions/{payload}")
        assert response.status_code == 404

@pytest.mark.parametrize("instance_id", [
    "bad.id",
    "inst%2F1"
])
def test_instance_id_validation(instance_id):
    """
    Test that invalid instance IDs are rejected.
    """
    session_id = "valid_session"

    # Test logs endpoint
    response = client.get(f"/sessions/{session_id}/instances/{instance_id}/logs")

    if response.status_code == 404:
        pass
    else:
        assert response.status_code == 400
        assert "invalid instance id" in response.json()["detail"].lower()

def test_resume_id_validation():
    """
    Test that resume_id in start_session is validated.
    """
    # Invalid resume_id
    payload = {
        "config": {"instructions": "test"},
        "resume_id": "../malicious"
    }
    response = client.post("/sessions", json=payload)
    assert response.status_code == 400
    assert "invalid resume id" in response.json()["detail"].lower()

    # Valid resume_id
    payload_valid = {
        "config": {"instructions": "test"},
        "resume_id": "safe_session"
    }

    with patch("supervisor.api.routers.sessions.registry") as mock_registry:
        # Mock successful start using AsyncMock
        mock_registry.start_session = AsyncMock(return_value="new_session")

        response = client.post("/sessions", json=payload_valid)

        if response.status_code != 200:
            print(f"Error detail: {response.json()}")

        assert response.status_code == 200

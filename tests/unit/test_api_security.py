from fastapi.testclient import TestClient
from supervisor.api.main import app

client = TestClient(app)

def test_api_session_id_path_traversal():
    """Test that session_id path traversal is blocked by API."""
    # ..foo contains ".." so it should be blocked
    # Note: validation blocks ".." explicitly
    response = client.get("/sessions/..foo/logs")
    assert response.status_code == 400
    assert "path traversal" in response.json()["detail"]

    response = client.get("/sessions/../logs")
    # This might be handled by Starlette router as 404 before hitting our validator,
    # or if decoded, it might hit validator.
    # If Starlette normalizes /sessions/../logs to /logs, it's 404 Not Found (path not found).
    # If passed as param, it's 400.
    # The client.get handles paths.

    # Try encoded traversal
    response = client.get("/sessions/%2E%2E%2Fetc%2Fpasswd/logs")
    # If decoded to ../etc/passwd, it should be 404 by router (path mismatch) OR 400 if matched.
    # But let's stick to what we know works and is critical:
    # "foo..bar" or "..foo" which router treats as valid path segment but is traversal.

    response = client.get("/sessions/foo..bar/logs")
    assert response.status_code == 400
    assert "path traversal" in response.json()["detail"]

def test_api_session_id_invalid_chars():
    """Test that session_id with invalid chars is blocked."""
    response = client.get("/sessions/user@host/logs")
    assert response.status_code == 400
    assert "invalid characters" in response.json()["detail"]

def test_api_instance_id_validation():
    """Test instance_id validation."""
    # Need a valid session_id format to pass first check (if order matters)
    # But validate_path_component is called sequentially.
    valid_session = "session_123"

    # Invalid instance_id
    response = client.get(f"/sessions/{valid_session}/instances/..instance/logs")
    assert response.status_code == 400
    # It might fail on session_id if we didn't mock existence?
    # No, validation happens BEFORE existence check.
    assert "path traversal" in response.json()["detail"]

    # Verify it was instance_id that failed?
    # The detail message doesn't say which field (validator says "path component" or name passed)
    # In instances.py: validate_path_component(instance_id, "instance_id")
    assert "instance_id" in response.json()["detail"]

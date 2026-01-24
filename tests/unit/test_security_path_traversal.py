
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock

from supervisor.api.security import validate_path_component
# We need to import app. If imports fail due to environment, unit tests for function are still valid.
try:
    from supervisor.api.main import app
    client = TestClient(app)
except ImportError:
    client = None

def test_validate_path_component_valid():
    assert validate_path_component("abc-123") == "abc-123"
    assert validate_path_component("session_1") == "session_1"
    assert validate_path_component("instance-id-with-dashes") == "instance-id-with-dashes"

def test_validate_path_component_invalid():
    with pytest.raises(HTTPException) as exc:
        validate_path_component("..")
    assert exc.value.status_code == 400
    assert "Invalid ID" in exc.value.detail

    with pytest.raises(HTTPException) as exc:
        validate_path_component(".")
    assert exc.value.status_code == 400
    assert "Invalid ID" in exc.value.detail

    with pytest.raises(HTTPException) as exc:
        validate_path_component("a/b")
    assert exc.value.status_code == 400

    with pytest.raises(HTTPException) as exc:
        validate_path_component("a\\b")
    assert exc.value.status_code == 400

    with pytest.raises(HTTPException) as exc:
        validate_path_component("../etc/passwd", name="test")
    assert exc.value.status_code == 400
    assert "Invalid test" in exc.value.detail

    with pytest.raises(HTTPException) as exc:
        validate_path_component("")
    assert exc.value.status_code == 400

@pytest.mark.skipif(client is None, reason="API app could not be imported")
def test_api_instance_logs_path_traversal_dots():
    # Test instance_id traversal with just dots (no slashes)
    # This should be routed to the endpoint and then rejected by validation
    response = client.get("/sessions/dummy/instances/%2E%2E/logs")
    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid instance ID"

@pytest.mark.skipif(client is None, reason="API app could not be imported")
def test_api_session_id_path_traversal_dots():
    # Test session_id traversal
    response = client.get("/sessions/%2E%2E/instances/id/logs")
    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid session ID"

@pytest.mark.skipif(client is None, reason="API app could not be imported")
def test_api_session_delete_path_traversal_dots():
    # Test session deletion path traversal
    response = client.delete("/sessions/%2E%2E")
    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid session ID"

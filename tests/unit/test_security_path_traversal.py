
import pytest
from fastapi import HTTPException
from supervisor.security_utils import validate_path_component
from supervisor.api.routers.instances import router as instances_router
from supervisor.api.routers.sessions import router as sessions_router
from fastapi import FastAPI
from fastapi.testclient import TestClient

# Test validate_path_component
def test_validate_path_component_valid():
    assert validate_path_component("abc") == "abc"
    assert validate_path_component("123") == "123"
    assert validate_path_component("abc-123_DEF") == "abc-123_DEF"
    assert validate_path_component(".hidden") == ".hidden" # allowed as filename

def test_validate_path_component_invalid():
    with pytest.raises(HTTPException) as exc:
        validate_path_component("")
    assert exc.value.status_code == 400

    with pytest.raises(HTTPException) as exc:
        validate_path_component("..")
    assert exc.value.status_code == 400

    with pytest.raises(HTTPException) as exc:
        validate_path_component("foo/bar")
    assert exc.value.status_code == 400

    with pytest.raises(HTTPException) as exc:
        validate_path_component("foo\\bar")
    assert exc.value.status_code == 400

    with pytest.raises(HTTPException) as exc:
        validate_path_component("../foo")
    assert exc.value.status_code == 400

    with pytest.raises(HTTPException) as exc:
        validate_path_component("foo/..")
    assert exc.value.status_code == 400

    with pytest.raises(HTTPException) as exc:
        validate_path_component(".")
    assert exc.value.status_code == 400

    with pytest.raises(HTTPException) as exc:
        validate_path_component("foo\0bar")
    assert exc.value.status_code == 400

# Integration tests using TestClient
app = FastAPI()
app.include_router(instances_router)
# Session router is mounted at root in the app usually, but here we can mount it
app.include_router(sessions_router, prefix="/sessions")

client = TestClient(app)

def test_api_validation_traversal():
    # Test valid request (should be 404 because session/instance doesn't exist, but pass validation)
    # Note: We need to mock registry or allow it to fail
    # In this environment, registry.get_session returns None, so it tries file lookup
    # and returns 404 "Instance log not found" or "Session not found"

    response = client.get("/sessions/valid_session/instances/valid_instance/logs")
    # Should not be 400
    assert response.status_code != 400

    # Test invalid session_id
    # We use ".." which is caught by validation
    # URL: /sessions/../instances/... -> this resolves to /instances/... which is 404
    # So we use "sess..ion" to trigger validation but pass URL routing
    response = client.get("/sessions/sess..ion/instances/valid_instance/logs")
    assert response.status_code == 400
    assert "Invalid characters" in response.json()["detail"]

    # Test invalid instance_id
    response = client.get("/sessions/valid_session/instances/inst..ance/logs")
    assert response.status_code == 400
    assert "Invalid characters" in response.json()["detail"]

def test_session_deletion_validation():
    # Test delete session with invalid ID
    response = client.delete("/sessions/sess..ion")
    assert response.status_code == 400
    assert "Invalid characters" in response.json()["detail"]

def test_session_logs_validation():
    response = client.get("/sessions/sess..ion/logs")
    assert response.status_code == 400
    assert "Invalid characters" in response.json()["detail"]

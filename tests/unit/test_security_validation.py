from fastapi import HTTPException
import pytest
from supervisor.api.main import _validate_id, get_session_logs, list_instances, get_instance_logs, start_session, SessionCreate
from unittest.mock import AsyncMock, patch

def test_validate_id_valid():
    assert _validate_id("valid-id") == "valid-id"
    assert _validate_id("valid_id_123") == "valid_id_123"
    assert _validate_id("session_1740000000") == "session_1740000000"

def test_validate_id_path_traversal():
    with pytest.raises(HTTPException) as exc:
        _validate_id("../bad")
    assert exc.value.status_code == 400
    assert "Path traversal" in exc.value.detail

    with pytest.raises(HTTPException) as exc:
        _validate_id("bad/path")
    assert exc.value.status_code == 400

    with pytest.raises(HTTPException) as exc:
        _validate_id("bad\\path")
    assert exc.value.status_code == 400

    with pytest.raises(HTTPException) as exc:
        _validate_id("..")
    assert exc.value.status_code == 400

def test_validate_id_control_chars():
    with pytest.raises(HTTPException) as exc:
        _validate_id("bad\x00id")
    assert exc.value.status_code == 400
    assert "Control characters" in exc.value.detail

    with pytest.raises(HTTPException) as exc:
        _validate_id("bad\nid")
    assert exc.value.status_code == 400

@pytest.mark.asyncio
async def test_endpoints_validation():
    """Test that endpoints actually call _validate_id."""

    # Test session_id validation in get_session_logs
    with pytest.raises(HTTPException) as exc:
        await get_session_logs(session_id="../malicious")
    assert exc.value.status_code == 400
    assert "Invalid session ID" in exc.value.detail

    # Test session_id validation in list_instances
    with pytest.raises(HTTPException) as exc:
        await list_instances(session_id="bad/session")
    assert exc.value.status_code == 400

    # Test instance_id validation in get_instance_logs
    # Valid session_id, invalid instance_id
    # We mock registry.get_session to return None (historical) or object
    # If we return object, it calls read_instance_logs

    with patch("supervisor.api.main.registry") as mock_registry:
        mock_registry.get_session.return_value = None

        with pytest.raises(HTTPException) as exc:
            await get_instance_logs(session_id="valid-session", instance_id="../config")
        assert exc.value.status_code == 400
        assert "Invalid instance ID" in exc.value.detail

        with pytest.raises(HTTPException) as exc:
            await get_instance_logs(session_id="bad/session", instance_id="valid-instance")
        assert exc.value.status_code == 400
        assert "Invalid session ID" in exc.value.detail

@pytest.mark.asyncio
async def test_start_session_resume_id_validation():
    """Test that start_session validates resume_id."""

    data = SessionCreate(resume_id="../malicious")

    with pytest.raises(HTTPException) as exc:
        await start_session(data)
    assert exc.value.status_code == 400
    assert "Invalid resume ID" in exc.value.detail

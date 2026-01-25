import pytest
from fastapi import HTTPException
from supervisor.security_utils import validate_path_component

def test_validate_path_component_valid():
    """Test valid inputs for path component validation."""
    assert validate_path_component("session-123", "Session ID") == "session-123"
    assert validate_path_component("user_name", "User") == "user_name"
    assert validate_path_component("file.txt", "File") == "file.txt"
    assert validate_path_component("12345", "ID") == "12345"
    assert validate_path_component("Instance-1_2.3", "ID") == "Instance-1_2.3"

def test_validate_path_component_invalid_chars():
    """Test inputs with invalid characters."""
    with pytest.raises(HTTPException) as exc:
        validate_path_component("session/123", "Session ID")
    assert exc.value.status_code == 400
    assert "cannot contain path separators" in exc.value.detail

    with pytest.raises(HTTPException) as exc:
        validate_path_component("session\\123", "Session ID")
    assert exc.value.status_code == 400
    assert "cannot contain path separators" in exc.value.detail

    with pytest.raises(HTTPException) as exc:
        validate_path_component("invalid char!", "ID")
    assert exc.value.status_code == 400
    assert "contains invalid characters" in exc.value.detail

    with pytest.raises(HTTPException) as exc:
        validate_path_component("space char", "ID")
    assert exc.value.status_code == 400
    assert "contains invalid characters" in exc.value.detail

def test_validate_path_component_traversal():
    """Test inputs attempting traversal."""
    with pytest.raises(HTTPException) as exc:
        validate_path_component("..", "ID")
    assert exc.value.status_code == 400
    assert "cannot be '.' or '..'" in exc.value.detail

    with pytest.raises(HTTPException) as exc:
        validate_path_component(".", "ID")
    assert exc.value.status_code == 400
    assert "cannot be '.' or '..'" in exc.value.detail

    # Indirect traversal via separators
    with pytest.raises(HTTPException) as exc:
        validate_path_component("../etc/passwd", "ID")
    assert exc.value.status_code == 400

def test_vulnerability_simulation_instances_router():
    """
    Simulate the vulnerability in supervisor/api/routers/instances.py
    where unvalidated instance_id is used in path construction.
    """
    # session_dir = Path("./logs/supervisor_test_session")
    instance_id_malicious = "../../etc/passwd"

    # Vulnerable code pattern from instances.py:
    # instance_log = session_dir / "codex_instances" / instance_id / "conversation.log"

    # unsafe_path = session_dir / "codex_instances" / instance_id_malicious / "conversation.log"

    # Verify that the path construction allows traversal conceptually
    # Note: Path('/').joinpath('..') doesn't collapse unless resolved, but os.path.join or use in open() does.
    # Here we just verify that validation catches the malicious input.

    with pytest.raises(HTTPException) as exc:
        validate_path_component(instance_id_malicious, "Instance ID")

    assert exc.value.status_code == 400
    assert "cannot contain path separators" in exc.value.detail

def test_vulnerability_simulation_sessions_router():
    """
    Simulate potential vulnerability in supervisor/api/routers/sessions.py
    """
    session_id_malicious = "../../../root"

    # Vulnerable code pattern:
    # session_dir = Path("./logs") / f"supervisor_{session_id}"

    with pytest.raises(HTTPException) as exc:
        validate_path_component(session_id_malicious, "Session ID")

    assert exc.value.status_code == 400

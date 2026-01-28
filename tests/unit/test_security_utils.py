import pytest
from fastapi import HTTPException
from supervisor.security_utils import validate_path_component

def test_validate_path_component_valid():
    """Test valid inputs."""
    assert validate_path_component("session123") == "session123"
    assert validate_path_component("my-session") == "my-session"
    assert validate_path_component("my_session") == "my_session"
    assert validate_path_component("file.txt") == "file.txt"
    assert validate_path_component("123") == "123"

def test_validate_path_component_traversal():
    """Test inputs with traversal attempts."""
    with pytest.raises(HTTPException) as exc:
        validate_path_component("..")
    assert exc.value.status_code == 400
    assert "path traversal" in exc.value.detail

    with pytest.raises(HTTPException) as exc:
        validate_path_component("../etc")
    assert exc.value.status_code == 400
    # regex catches / first or ..?
    # regex doesn't match /
    # but we have explicit checks

    with pytest.raises(HTTPException) as exc:
        validate_path_component("foo/bar")
    assert exc.value.status_code == 400

    with pytest.raises(HTTPException) as exc:
        validate_path_component("..foo")
    assert exc.value.status_code == 400
    assert "path traversal" in exc.value.detail

    with pytest.raises(HTTPException) as exc:
        validate_path_component("foo..bar")
    assert exc.value.status_code == 400
    assert "path traversal" in exc.value.detail

def test_validate_path_component_invalid_chars():
    """Test inputs with invalid characters."""
    with pytest.raises(HTTPException) as exc:
        validate_path_component("session 1")
    assert exc.value.status_code == 400
    assert "invalid characters" in exc.value.detail

    with pytest.raises(HTTPException) as exc:
        validate_path_component("user@host")
    assert exc.value.status_code == 400

    with pytest.raises(HTTPException) as exc:
        validate_path_component("$HOME")
    assert exc.value.status_code == 400

def test_validate_path_component_null_byte():
    """Test inputs with null bytes."""
    with pytest.raises(HTTPException) as exc:
        validate_path_component("session\0")
    assert exc.value.status_code == 400
    assert "null byte" in exc.value.detail

def test_validate_path_component_empty():
    """Test empty input."""
    with pytest.raises(HTTPException) as exc:
        validate_path_component("")
    assert exc.value.status_code == 400
    assert "empty" in exc.value.detail

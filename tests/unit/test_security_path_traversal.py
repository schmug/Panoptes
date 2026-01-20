import pytest
from fastapi import HTTPException
from supervisor.api.validation import validate_id

def test_validate_id_valid():
    """Test valid IDs are accepted."""
    assert validate_id("test", "id") == "test"
    assert validate_id("test_1", "id") == "test_1"
    assert validate_id("test-2", "id") == "test-2"
    assert validate_id("TEST_3", "id") == "TEST_3"
    assert validate_id("123", "id") == "123"

def test_validate_id_invalid():
    """Test invalid IDs are rejected."""
    # Path traversal attempts
    with pytest.raises(HTTPException) as excinfo:
        validate_id("../test", "id")
    assert excinfo.value.status_code == 400

    with pytest.raises(HTTPException) as excinfo:
        validate_id("test/..", "id")
    assert excinfo.value.status_code == 400

    with pytest.raises(HTTPException) as excinfo:
        validate_id("/etc/passwd", "id")
    assert excinfo.value.status_code == 400

    # Special characters
    with pytest.raises(HTTPException) as excinfo:
        validate_id("test space", "id")
    assert excinfo.value.status_code == 400

    with pytest.raises(HTTPException) as excinfo:
        validate_id("test@host", "id")
    assert excinfo.value.status_code == 400

    # Empty
    with pytest.raises(HTTPException) as excinfo:
        validate_id("", "id")
    assert excinfo.value.status_code == 400

import pytest
from fastapi import HTTPException
from supervisor.api.validation import validate_id

class TestSecurityValidation:
    """Tests for security validation functions."""

    def test_validate_id_valid_formats(self):
        """Test that valid ID formats are accepted."""
        valid_ids = [
            "session_123",
            "instance-abc",
            "1234567890",
            "session_with_underscores",
            "instance-with-hyphens",
            "mixed_CASE-123"
        ]
        for id_val in valid_ids:
            assert validate_id(id_val) == id_val

    def test_validate_id_path_traversal(self):
        """Test that path traversal attempts are rejected."""
        malicious_ids = [
            "../etc/passwd",
            "../../secret",
            "/absolute/path",
            "relative/path",
            "normal_id/../traversal",
            "..\\windows\\traversal"
        ]
        for id_val in malicious_ids:
            with pytest.raises(HTTPException) as exc:
                validate_id(id_val)
            assert exc.value.status_code == 400
            assert "Invalid ID format" in str(exc.value.detail)

    def test_validate_id_injection_chars(self):
        """Test that potential injection characters are rejected."""
        malicious_ids = [
            "id; rm -rf /",
            "id && command",
            "id | pipe",
            "$(command)",
            "`command`",
            "id\nnewline",
            "id\0null"
        ]
        for id_val in malicious_ids:
            with pytest.raises(HTTPException) as exc:
                validate_id(id_val)
            assert exc.value.status_code == 400

    def test_validate_id_empty_null(self):
        """Test that empty or None values are rejected."""
        with pytest.raises(HTTPException) as exc:
            validate_id("")
        assert exc.value.status_code == 400
        assert "cannot be empty" in str(exc.value.detail)

        with pytest.raises(HTTPException) as exc:
            validate_id(None)
        assert exc.value.status_code == 400

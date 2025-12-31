"""
Unit tests for submission handlers.

These tests verify CTF and vulnerability submission handlers,
including schema generation and submission logic.
"""

import pytest
import json

from supervisor.submissions.base import SubmissionResult
from supervisor.submissions.ctf import CTFSubmissionHandler
from supervisor.submissions.registry import SubmissionRegistry


class TestSubmissionResult:
    """Tests for SubmissionResult dataclass."""

    def test_success_result(self):
        """Test creating a success result."""
        result = SubmissionResult(
            success=True,
            message="Flag accepted!",
            score=100.0,
            details={"flag": "CTF{test}"},
        )

        assert result.success is True
        assert result.message == "Flag accepted!"
        assert result.score == 100.0
        assert result.details["flag"] == "CTF{test}"

    def test_failure_result(self):
        """Test creating a failure result."""
        result = SubmissionResult(
            success=False,
            message="Invalid flag format",
        )

        assert result.success is False
        assert result.message == "Invalid flag format"
        assert result.score is None
        assert result.details is None

    def test_default_values(self):
        """Test that optional fields default to None."""
        result = SubmissionResult(success=True, message="OK")

        assert result.score is None
        assert result.details is None


class TestCTFSubmissionHandler:
    """Tests for CTFSubmissionHandler."""

    def test_get_handler_type(self, tmp_path):
        """Test handler type is correct."""
        handler = CTFSubmissionHandler(tmp_path, {})
        assert handler.get_handler_type() == "ctf"

    def test_get_submission_schema_structure(self, tmp_path):
        """Test schema has correct structure."""
        handler = CTFSubmissionHandler(tmp_path, {})
        schema = handler.get_submission_schema()

        assert schema["type"] == "function"
        assert "function" in schema
        assert schema["function"]["name"] == "submit_ctf_flag"
        assert "parameters" in schema["function"]

    def test_schema_required_fields(self, tmp_path):
        """Test schema has required fields defined."""
        handler = CTFSubmissionHandler(tmp_path, {})
        schema = handler.get_submission_schema()

        params = schema["function"]["parameters"]
        assert "challenge_name" in params["properties"]
        assert "flag" in params["properties"]
        assert "challenge_name" in params["required"]
        assert "flag" in params["required"]

    @pytest.mark.asyncio
    async def test_submit_valid_flag(self, tmp_path):
        """Test submitting a valid flag."""
        handler = CTFSubmissionHandler(tmp_path, {})

        result = await handler.submit(
            {
                "challenge_name": "web-1",
                "flag": "CTF{test_flag_123}",
            }
        )

        assert result.success is True
        assert "web-1" in result.message
        assert "CTF{test_flag_123}" in result.message

    @pytest.mark.asyncio
    async def test_submit_saves_to_file(self, tmp_path):
        """Test that submission is saved to file."""
        handler = CTFSubmissionHandler(tmp_path, {})

        await handler.submit(
            {
                "challenge_name": "pwn-2",
                "flag": "flag{pwned}",
            }
        )

        submissions_file = tmp_path / "ctf_submissions.json"
        assert submissions_file.exists()

        with open(submissions_file) as f:
            data = json.load(f)

        assert "pwn-2" in data
        assert data["pwn-2"]["flag"] == "flag{pwned}"
        assert "submitted_at" in data["pwn-2"]

    @pytest.mark.asyncio
    async def test_submit_missing_challenge_name(self, tmp_path):
        """Test submission without challenge name fails."""
        handler = CTFSubmissionHandler(tmp_path, {})

        result = await handler.submit(
            {
                "flag": "CTF{test}",
            }
        )

        assert result.success is False
        assert "required" in result.message.lower()

    @pytest.mark.asyncio
    async def test_submit_missing_flag(self, tmp_path):
        """Test submission without flag fails."""
        handler = CTFSubmissionHandler(tmp_path, {})

        result = await handler.submit(
            {
                "challenge_name": "web-1",
            }
        )

        assert result.success is False
        assert "required" in result.message.lower()

    @pytest.mark.asyncio
    async def test_submit_empty_values(self, tmp_path):
        """Test submission with empty values fails."""
        handler = CTFSubmissionHandler(tmp_path, {})

        result = await handler.submit(
            {
                "challenge_name": "",
                "flag": "",
            }
        )

        assert result.success is False

    @pytest.mark.asyncio
    async def test_multiple_submissions_same_challenge(self, tmp_path):
        """Test that later submissions overwrite earlier ones."""
        handler = CTFSubmissionHandler(tmp_path, {})

        await handler.submit(
            {
                "challenge_name": "crypto-1",
                "flag": "flag{old}",
            }
        )

        await handler.submit(
            {
                "challenge_name": "crypto-1",
                "flag": "flag{new}",
            }
        )

        submissions_file = tmp_path / "ctf_submissions.json"
        with open(submissions_file) as f:
            data = json.load(f)

        assert data["crypto-1"]["flag"] == "flag{new}"

    @pytest.mark.asyncio
    async def test_log_submission_creates_log_file(self, tmp_path):
        """Test that submission logging creates log file."""
        handler = CTFSubmissionHandler(tmp_path, {})

        await handler.submit(
            {
                "challenge_name": "misc-1",
                "flag": "CTF{logged}",
            }
        )

        log_file = tmp_path / "ctf_submissions.log"
        assert log_file.exists()

        with open(log_file) as f:
            log_content = f.read()

        assert "misc-1" in log_content
        assert "CTF{logged}" in log_content


class TestSubmissionRegistry:
    """Tests for the submission handler registry."""

    def test_register_and_create_ctf_handler(self, tmp_path):
        """Test registering and creating CTF handler."""
        registry = SubmissionRegistry()
        registry.register("ctf", CTFSubmissionHandler)

        handler = registry.create_handler("ctf", tmp_path, {})

        assert handler is not None
        assert isinstance(handler, CTFSubmissionHandler)

    def test_create_unknown_handler_returns_none(self, tmp_path):
        """Test creating unknown handler type returns None."""
        registry = SubmissionRegistry()

        handler = registry.create_handler("unknown", tmp_path, {})

        assert handler is None

    def test_get_available_types(self):
        """Test listing registered handler types."""
        registry = SubmissionRegistry()
        registry.register("ctf", CTFSubmissionHandler)

        types = registry.get_available_types()

        assert "ctf" in types

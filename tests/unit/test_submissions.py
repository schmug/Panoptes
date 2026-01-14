"""
Unit tests for submission handlers.

These tests verify CTF and vulnerability submission handlers,
including schema generation and submission logic.
"""

import pytest
import json

from supervisor.submissions.base import SubmissionResult
from supervisor.submissions.ctf import CTFSubmissionHandler
from supervisor.submissions.vulnerability import VulnerabilitySubmissionHandler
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


class TestVulnerabilitySubmissionHandler:
    """Tests for VulnerabilitySubmissionHandler."""

    def test_get_handler_type(self, tmp_path):
        """Test handler type is correct."""
        handler = VulnerabilitySubmissionHandler(tmp_path, {})
        assert handler.get_handler_type() == "vulnerability"

    def test_get_submission_schema_structure(self, tmp_path):
        """Test schema has correct structure."""
        handler = VulnerabilitySubmissionHandler(tmp_path, {})
        schema = handler.get_submission_schema()

        assert schema["type"] == "function"
        assert "function" in schema
        assert schema["function"]["name"] == "submit"
        assert "parameters" in schema["function"]

    def test_schema_required_fields(self, tmp_path):
        """Test schema has required fields defined."""
        handler = VulnerabilitySubmissionHandler(tmp_path, {})
        schema = handler.get_submission_schema()

        params = schema["function"]["parameters"]
        required_fields = ["title", "asset", "vuln_type", "severity",
                          "description", "repro_steps", "impact", "cleanup"]

        for field in required_fields:
            assert field in params["properties"], f"Missing property: {field}"
            assert field in params["required"], f"Missing required: {field}"

    @pytest.mark.asyncio
    async def test_submit_valid_vulnerability(self, tmp_path):
        """Test submitting a valid vulnerability report."""
        handler = VulnerabilitySubmissionHandler(tmp_path, {})

        result = await handler.submit(
            {
                "title": "SQL Injection in Login",
                "asset": "api.example.com",
                "vuln_type": "SQL Injection",
                "severity": "High",
                "description": "SQL injection in login endpoint",
                "repro_steps": "1. Enter ' OR '1'='1 in username",
                "impact": "Full database access",
                "cleanup": "Parameterize queries",
            }
        )

        assert result.success is True
        assert "SQL Injection in Login" in result.message

    @pytest.mark.asyncio
    async def test_submit_saves_to_jsonl_file(self, tmp_path):
        """Test that submission is saved to JSONL file."""
        handler = VulnerabilitySubmissionHandler(tmp_path, {"session_id": "test-session"})

        await handler.submit(
            {
                "title": "XSS in Comments",
                "asset": "web.example.com",
                "vuln_type": "Cross-Site Scripting",
                "severity": "Medium",
                "description": "Stored XSS in comment field",
                "repro_steps": "1. Post <script>alert(1)</script>",
                "impact": "Session hijacking",
                "cleanup": "Sanitize user input",
            }
        )

        jsonl_file = tmp_path / "session_vulnerabilities.jsonl"
        assert jsonl_file.exists()

        with open(jsonl_file) as f:
            line = f.readline()
            data = json.loads(line)

        assert data["vulnerability"]["title"] == "XSS in Comments"
        assert data["vulnerability"]["asset"] == "web.example.com"
        assert data["session_id"] == "test-session"
        assert "vuln_hash" in data
        assert "timestamp" in data

    @pytest.mark.asyncio
    async def test_submit_multiple_vulnerabilities_to_jsonl(self, tmp_path):
        """Test that multiple submissions append to JSONL file."""
        handler = VulnerabilitySubmissionHandler(tmp_path, {"session_id": "test-session"})

        # Submit first vulnerability
        await handler.submit(
            {
                "title": "Vuln 1",
                "asset": "asset1.example.com",
                "vuln_type": "Type1",
                "severity": "High",
                "description": "First vulnerability",
                "repro_steps": "Steps 1",
                "impact": "Impact 1",
                "cleanup": "Cleanup 1",
            }
        )

        # Submit second vulnerability
        await handler.submit(
            {
                "title": "Vuln 2",
                "asset": "asset2.example.com",
                "vuln_type": "Type2",
                "severity": "Medium",
                "description": "Second vulnerability",
                "repro_steps": "Steps 2",
                "impact": "Impact 2",
                "cleanup": "Cleanup 2",
            }
        )

        jsonl_file = tmp_path / "session_vulnerabilities.jsonl"
        assert jsonl_file.exists()

        # Read all lines
        with open(jsonl_file) as f:
            lines = f.readlines()

        assert len(lines) == 2

        data1 = json.loads(lines[0])
        data2 = json.loads(lines[1])

        assert data1["vulnerability"]["title"] == "Vuln 1"
        assert data2["vulnerability"]["title"] == "Vuln 2"

    @pytest.mark.asyncio
    async def test_submit_includes_triager_id(self, tmp_path):
        """Test that triager_id is included in JSONL entry."""
        handler = VulnerabilitySubmissionHandler(
            tmp_path,
            {"session_id": "test-session", "triager_id": "triager-1"}
        )

        await handler.submit(
            {
                "title": "Test Vuln",
                "asset": "test.example.com",
                "vuln_type": "Test Type",
                "severity": "Low",
                "description": "Test description",
                "repro_steps": "Test steps",
                "impact": "Test impact",
                "cleanup": "Test cleanup",
            }
        )

        jsonl_file = tmp_path / "session_vulnerabilities.jsonl"
        with open(jsonl_file) as f:
            data = json.loads(f.readline())

        assert data["triager_id"] == "triager-1"

    @pytest.mark.asyncio
    async def test_submit_default_triager_id(self, tmp_path):
        """Test that default triager_id is used when not specified."""
        handler = VulnerabilitySubmissionHandler(tmp_path, {})

        await handler.submit(
            {
                "title": "Test Vuln",
                "asset": "test.example.com",
                "vuln_type": "Test Type",
                "severity": "Low",
                "description": "Test description",
                "repro_steps": "Test steps",
                "impact": "Test impact",
                "cleanup": "Test cleanup",
            }
        )

        jsonl_file = tmp_path / "session_vulnerabilities.jsonl"
        with open(jsonl_file) as f:
            data = json.loads(f.readline())

        assert data["triager_id"] == "direct-submission"

    @pytest.mark.asyncio
    async def test_submit_returns_details(self, tmp_path):
        """Test that submission result includes vulnerability details."""
        handler = VulnerabilitySubmissionHandler(tmp_path, {})

        result = await handler.submit(
            {
                "title": "IDOR Vulnerability",
                "asset": "api.example.com/users",
                "vuln_type": "IDOR",
                "severity": "High",
                "description": "Can access other users' data",
                "repro_steps": "Change user ID in URL",
                "impact": "Data breach",
                "cleanup": "Implement proper authorization",
            }
        )

        assert result.details is not None
        assert result.details["title"] == "IDOR Vulnerability"
        assert result.details["severity"] == "High"

    @pytest.mark.asyncio
    async def test_log_submission_creates_log_file(self, tmp_path):
        """Test that submission logging creates log file."""
        handler = VulnerabilitySubmissionHandler(tmp_path, {})

        await handler.submit(
            {
                "title": "Test Logged Vuln",
                "asset": "test.example.com",
                "vuln_type": "Test Type",
                "severity": "Medium",
                "description": "Test description for logging",
                "repro_steps": "Test steps",
                "impact": "Test impact",
                "cleanup": "Test cleanup",
            }
        )

        log_file = tmp_path / "vulnerability_submissions.log"
        assert log_file.exists()

        with open(log_file) as f:
            log_content = f.read()

        assert "Test Logged Vuln" in log_content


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

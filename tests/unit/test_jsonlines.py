"""
Unit tests for JSONLinesSubmissionHandler.

These tests verify JSON Lines export functionality including schema generation,
file creation, vulnerability loading, deduplication, and CTF integration.
"""

import pytest
import json

from supervisor.submissions.jsonlines import (
    JSONLinesSubmissionHandler,
    get_jsonlines_from_session,
)
from supervisor.submissions.base import SubmissionResult


class TestJSONLinesSubmissionHandler:
    """Tests for JSONLinesSubmissionHandler."""

    def test_get_handler_type(self, tmp_path):
        """Test handler type is correct."""
        handler = JSONLinesSubmissionHandler(tmp_path, {})
        assert handler.get_handler_type() == "jsonlines"

    def test_get_submission_schema_structure(self, tmp_path):
        """Test schema has correct structure."""
        handler = JSONLinesSubmissionHandler(tmp_path, {})
        schema = handler.get_submission_schema()

        assert schema["type"] == "function"
        assert "function" in schema
        assert schema["function"]["name"] == "export_jsonlines"
        assert "parameters" in schema["function"]

    def test_schema_optional_fields(self, tmp_path):
        """Test schema has optional fields defined."""
        handler = JSONLinesSubmissionHandler(tmp_path, {})
        schema = handler.get_submission_schema()

        params = schema["function"]["parameters"]
        assert "output_path" in params["properties"]
        assert "include_ctf" in params["properties"]
        assert params["required"] == []

    @pytest.mark.asyncio
    async def test_submit_default_output(self, tmp_path):
        """Test submitting with default output path."""
        handler = JSONLinesSubmissionHandler(tmp_path, {})

        result = await handler.submit({})

        assert result.success is True
        assert "vulnerabilities.jsonl" in result.message
        assert result.details["format"] == "jsonlines"

        # Verify file was created
        jsonl_file = tmp_path / "vulnerabilities.jsonl"
        assert jsonl_file.exists()

    @pytest.mark.asyncio
    async def test_submit_custom_output_path(self, tmp_path):
        """Test submitting with custom output path."""
        custom_path = tmp_path / "custom" / "output.jsonl"
        handler = JSONLinesSubmissionHandler(tmp_path, {})

        result = await handler.submit({"output_path": str(custom_path)})

        assert result.success is True
        assert str(custom_path) in result.message
        assert custom_path.exists()

    @pytest.mark.asyncio
    async def test_submit_creates_parent_directories(self, tmp_path):
        """Test that parent directories are created if needed."""
        nested_path = tmp_path / "a" / "b" / "c" / "output.jsonl"
        handler = JSONLinesSubmissionHandler(tmp_path, {})

        result = await handler.submit({"output_path": str(nested_path)})

        assert result.success is True
        assert nested_path.exists()
        assert nested_path.parent.exists()

    @pytest.mark.asyncio
    async def test_submit_empty_session(self, tmp_path):
        """Test submitting with no findings creates empty file."""
        handler = JSONLinesSubmissionHandler(tmp_path, {})

        result = await handler.submit({})

        assert result.success is True

        jsonl_file = tmp_path / "vulnerabilities.jsonl"
        content = jsonl_file.read_text()
        assert content == ""

    @pytest.mark.asyncio
    async def test_generate_jsonlines_empty(self, tmp_path):
        """Test generating JSON Lines with no data."""
        handler = JSONLinesSubmissionHandler(tmp_path, {})

        content = await handler.generate_jsonlines()

        assert content == ""

    @pytest.mark.asyncio
    async def test_load_session_vulnerabilities(self, tmp_path):
        """Test loading vulnerabilities from session_vulnerabilities.jsonl."""
        session_vulns = tmp_path / "session_vulnerabilities.jsonl"
        vuln_data = {
            "vulnerability": {
                "title": "SQL Injection",
                "asset": "api.example.com",
                "vuln_type": "injection",
                "severity": "high",
                "description": "SQL injection in login form",
            }
        }
        session_vulns.write_text(json.dumps(vuln_data) + "\n")

        handler = JSONLinesSubmissionHandler(tmp_path, {})
        content = await handler.generate_jsonlines()

        lines = content.strip().split("\n")
        assert len(lines) == 1

        vuln = json.loads(lines[0])
        assert vuln["title"] == "SQL Injection"
        assert vuln["asset"] == "api.example.com"
        assert vuln["vuln_type"] == "injection"

    @pytest.mark.asyncio
    async def test_load_vulnerability_logs(self, tmp_path):
        """Test loading from vulnerability_submissions.log."""
        vuln_log = tmp_path / "vulnerability_submissions.log"
        log_entry = {
            "timestamp": "2024-01-01T00:00:00Z",
            "submission_data": {
                "title": "XSS Vulnerability",
                "asset": "web.example.com",
                "vuln_type": "xss",
                "severity": "medium",
            },
        }
        vuln_log.write_text(json.dumps(log_entry) + "\n")

        handler = JSONLinesSubmissionHandler(tmp_path, {})
        content = await handler.generate_jsonlines()

        lines = content.strip().split("\n")
        assert len(lines) == 1

        vuln = json.loads(lines[0])
        assert vuln["title"] == "XSS Vulnerability"
        assert vuln["vuln_type"] == "xss"

    @pytest.mark.asyncio
    async def test_load_vulnerabilities_found_log(self, tmp_path):
        """Test loading from vulnerabilities_found.log (text format)."""
        vuln_found = tmp_path / "vulnerabilities_found.log"
        text_content = """
=== VULNERABILITY SUBMITTED TO SLACK ===
Title: CSRF Token Missing
Asset: app.example.com
Type: csrf
Severity: medium
Description:
The application does not validate CSRF tokens

Reproduction Steps:
1. Create malicious form
2. Submit cross-origin request

Impact:
Attackers can perform unauthorized actions

Cleanup:
Add CSRF protection
"""
        vuln_found.write_text(text_content)

        handler = JSONLinesSubmissionHandler(tmp_path, {})
        content = await handler.generate_jsonlines()

        lines = content.strip().split("\n")
        assert len(lines) == 1

        vuln = json.loads(lines[0])
        assert vuln["title"] == "CSRF Token Missing"
        assert vuln["asset"] == "app.example.com"
        assert vuln["vuln_type"] == "csrf"
        assert "CSRF tokens" in vuln["description"]
        assert "malicious form" in vuln["repro_steps"]

    @pytest.mark.asyncio
    async def test_load_triage_vulnerabilities(self, tmp_path):
        """Test loading from triage instance logs."""
        triage_dir = tmp_path / "triage_instances" / "triager_001"
        triage_dir.mkdir(parents=True)

        vuln_log = triage_dir / "vulnerabilities_found.log"
        text_content = """
=== VULNERABILITY SUBMITTED TO SLACK ===
Title: Path Traversal
Asset: file-server
Type: path_traversal
Severity: critical
Description:
Directory traversal vulnerability
"""
        vuln_log.write_text(text_content)

        handler = JSONLinesSubmissionHandler(tmp_path, {})
        content = await handler.generate_jsonlines()

        lines = content.strip().split("\n")
        assert len(lines) == 1

        vuln = json.loads(lines[0])
        assert vuln["title"] == "Path Traversal"
        assert vuln["asset"] == "file-server"

    @pytest.mark.asyncio
    async def test_include_ctf_findings(self, tmp_path):
        """Test including CTF findings with include_ctf=True."""
        ctf_file = tmp_path / "ctf_submissions.json"
        ctf_data = {
            "web-challenge": {
                "flag": "CTF{test_flag_123}",
                "submitted_at": "2024-01-01T00:00:00Z",
            }
        }
        ctf_file.write_text(json.dumps(ctf_data))

        handler = JSONLinesSubmissionHandler(tmp_path, {})
        content = await handler.generate_jsonlines(include_ctf=True)

        lines = content.strip().split("\n")
        assert len(lines) == 1

        finding = json.loads(lines[0])
        assert finding["type"] == "ctf_flag"
        assert finding["challenge_name"] == "web-challenge"
        assert finding["flag"] == "CTF{test_flag_123}"
        assert finding["title"] == "CTF Flag: web-challenge"

    @pytest.mark.asyncio
    async def test_exclude_ctf_findings_by_default(self, tmp_path):
        """Test that CTF findings are excluded by default."""
        ctf_file = tmp_path / "ctf_submissions.json"
        ctf_data = {
            "crypto-challenge": {
                "flag": "flag{crypto}",
                "submitted_at": "2024-01-01T00:00:00Z",
            }
        }
        ctf_file.write_text(json.dumps(ctf_data))

        handler = JSONLinesSubmissionHandler(tmp_path, {})
        content = await handler.generate_jsonlines(include_ctf=False)

        assert content == ""

    @pytest.mark.asyncio
    async def test_deduplication_by_hash(self, tmp_path):
        """Test that vulnerabilities with same hash are deduplicated."""
        session_vulns = tmp_path / "session_vulnerabilities.jsonl"
        vuln1 = {
            "vulnerability": {
                "title": "SQL Injection",
                "asset": "api.example.com",
                "vuln_hash": "abc123",
            }
        }
        vuln2 = {
            "vulnerability": {
                "title": "SQL Injection (duplicate)",
                "asset": "api.example.com",
                "vuln_hash": "abc123",
            }
        }
        session_vulns.write_text(json.dumps(vuln1) + "\n" + json.dumps(vuln2) + "\n")

        handler = JSONLinesSubmissionHandler(tmp_path, {})
        content = await handler.generate_jsonlines()

        lines = content.strip().split("\n")
        assert len(lines) == 1  # Only one vulnerability should be present

    @pytest.mark.asyncio
    async def test_deduplication_by_fields(self, tmp_path):
        """Test that vulnerabilities with same fields are deduplicated."""
        session_vulns = tmp_path / "session_vulnerabilities.jsonl"
        vuln1 = {
            "vulnerability": {
                "title": "XSS",
                "asset": "web.example.com",
                "vuln_type": "xss",
                "description": "Reflected XSS in search parameter",
            }
        }
        vuln2 = {
            "vulnerability": {
                "title": "XSS",
                "asset": "web.example.com",
                "vuln_type": "xss",
                "description": "Reflected XSS in search parameter",
            }
        }
        session_vulns.write_text(json.dumps(vuln1) + "\n" + json.dumps(vuln2) + "\n")

        handler = JSONLinesSubmissionHandler(tmp_path, {})
        content = await handler.generate_jsonlines()

        lines = content.strip().split("\n")
        assert len(lines) == 1

    @pytest.mark.asyncio
    async def test_multiple_sources_combined(self, tmp_path):
        """Test that vulnerabilities from multiple sources are combined."""
        # Add session vulnerability
        session_vulns = tmp_path / "session_vulnerabilities.jsonl"
        session_vulns.write_text(
            json.dumps({"vulnerability": {"title": "Vuln 1", "asset": "host1"}}) + "\n"
        )

        # Add vulnerability log
        vuln_log = tmp_path / "vulnerability_submissions.log"
        vuln_log.write_text(
            json.dumps({"submission_data": {"title": "Vuln 2", "asset": "host2"}})
            + "\n"
        )

        # Add CTF finding
        ctf_file = tmp_path / "ctf_submissions.json"
        ctf_file.write_text(
            json.dumps({"challenge": {"flag": "CTF{test}", "submitted_at": "now"}})
        )

        handler = JSONLinesSubmissionHandler(tmp_path, {})
        content = await handler.generate_jsonlines(include_ctf=True)

        lines = content.strip().split("\n")
        assert len(lines) == 3  # 2 vulns + 1 CTF

    @pytest.mark.asyncio
    async def test_jsonlines_format_one_per_line(self, tmp_path):
        """Test that output is valid JSON Lines format (one JSON per line)."""
        session_vulns = tmp_path / "session_vulnerabilities.jsonl"
        session_vulns.write_text(
            json.dumps({"vulnerability": {"title": "V1", "asset": "h1"}})
            + "\n"
            + json.dumps({"vulnerability": {"title": "V2", "asset": "h2"}})
            + "\n"
        )

        handler = JSONLinesSubmissionHandler(tmp_path, {})
        content = await handler.generate_jsonlines()

        lines = content.strip().split("\n")
        assert len(lines) == 2

        # Each line should be valid JSON
        for line in lines:
            obj = json.loads(line)
            assert isinstance(obj, dict)
            assert "title" in obj

    @pytest.mark.asyncio
    async def test_jsonlines_sorted_keys(self, tmp_path):
        """Test that JSON objects have sorted keys for consistency."""
        session_vulns = tmp_path / "session_vulnerabilities.jsonl"
        session_vulns.write_text(
            json.dumps(
                {
                    "vulnerability": {
                        "title": "Test",
                        "asset": "host",
                        "vuln_type": "xss",
                    }
                }
            )
            + "\n"
        )

        handler = JSONLinesSubmissionHandler(tmp_path, {})
        content = await handler.generate_jsonlines()

        # Verify keys are sorted in output
        line = content.strip()
        obj = json.loads(line)
        keys = list(obj.keys())
        assert keys == sorted(keys)

    @pytest.mark.asyncio
    async def test_invalid_json_lines_skipped(self, tmp_path):
        """Test that invalid JSON lines are skipped gracefully."""
        session_vulns = tmp_path / "session_vulnerabilities.jsonl"
        session_vulns.write_text(
            json.dumps({"vulnerability": {"title": "Valid", "asset": "host"}})
            + "\n"
            + "invalid json line\n"
            + json.dumps({"vulnerability": {"title": "Also Valid", "asset": "host2"}})
            + "\n"
        )

        handler = JSONLinesSubmissionHandler(tmp_path, {})
        content = await handler.generate_jsonlines()

        lines = content.strip().split("\n")
        assert len(lines) == 2  # Only valid entries

    @pytest.mark.asyncio
    async def test_empty_lines_skipped(self, tmp_path):
        """Test that empty lines are skipped."""
        session_vulns = tmp_path / "session_vulnerabilities.jsonl"
        session_vulns.write_text(
            json.dumps({"vulnerability": {"title": "Test", "asset": "host"}}) + "\n\n\n"
        )

        handler = JSONLinesSubmissionHandler(tmp_path, {})
        content = await handler.generate_jsonlines()

        lines = content.strip().split("\n")
        assert len(lines) == 1

    @pytest.mark.asyncio
    async def test_submit_logs_submission(self, tmp_path):
        """Test that submissions are logged."""
        handler = JSONLinesSubmissionHandler(tmp_path, {})

        await handler.submit({})

        log_file = tmp_path / "jsonlines_submissions.log"
        assert log_file.exists()

        with open(log_file) as f:
            log_content = f.read()

        assert "vulnerabilities.jsonl" in log_content

    @pytest.mark.asyncio
    async def test_get_jsonlines_from_session(self, tmp_path):
        """Test convenience function for API endpoints."""
        session_vulns = tmp_path / "session_vulnerabilities.jsonl"
        session_vulns.write_text(
            json.dumps({"vulnerability": {"title": "API Test", "asset": "api"}}) + "\n"
        )

        content = await get_jsonlines_from_session(tmp_path)

        assert content is not None
        assert "API Test" in content

    @pytest.mark.asyncio
    async def test_vulnerability_without_title_skipped(self, tmp_path):
        """Test that vulnerabilities without title are skipped."""
        session_vulns = tmp_path / "session_vulnerabilities.jsonl"
        session_vulns.write_text(
            json.dumps({"vulnerability": {"asset": "host", "vuln_type": "xss"}}) + "\n"
        )

        handler = JSONLinesSubmissionHandler(tmp_path, {})
        content = await handler.generate_jsonlines()

        assert content == ""

    @pytest.mark.asyncio
    async def test_newline_termination(self, tmp_path):
        """Test that output ends with newline when non-empty."""
        session_vulns = tmp_path / "session_vulnerabilities.jsonl"
        session_vulns.write_text(
            json.dumps({"vulnerability": {"title": "Test", "asset": "host"}}) + "\n"
        )

        handler = JSONLinesSubmissionHandler(tmp_path, {})
        content = await handler.generate_jsonlines()

        assert content.endswith("\n")
        assert content != "\n"  # Not just a newline

    @pytest.mark.asyncio
    async def test_empty_output_no_trailing_newline(self, tmp_path):
        """Test that empty output has no trailing newline."""
        handler = JSONLinesSubmissionHandler(tmp_path, {})
        content = await handler.generate_jsonlines()

        assert content == ""

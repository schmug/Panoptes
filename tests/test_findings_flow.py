"""
Integration tests for findings data flow.

These tests verify the complete data flow from submission handlers through
storage to API endpoints for both CTF and vulnerability findings.

This test was added to prevent regression of the bug where vulnerability
submissions in benchmark mode were not being persisted to the correct
storage file (session_vulnerabilities.jsonl) that the API reads from.
"""

import json
import pytest
from pathlib import Path
from typing import Any, Dict
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from supervisor.submissions.ctf import CTFSubmissionHandler
from supervisor.submissions.vulnerability import VulnerabilitySubmissionHandler
from supervisor.vulnerability_storage import (
    VulnerabilityStorage,
    get_session_vulnerability_storage,
)


class TestCTFFindingsFlow:
    """Integration tests for CTF findings data flow."""

    @pytest.mark.asyncio
    async def test_ctf_submission_to_api_response(self, tmp_path: Path) -> None:
        """Test that CTF submissions are stored and readable by API."""
        # Arrange: Create a CTF submission handler
        session_dir = tmp_path / "supervisor_test_session"
        session_dir.mkdir()

        handler = CTFSubmissionHandler(session_dir, {})

        # Act: Submit a flag
        await handler.submit(
            {
                "challenge_name": "web-challenge-1",
                "flag": "CTF{integration_test_flag}",
            }
        )

        # Assert: Verify file was created in correct location
        submissions_file = session_dir / "ctf_submissions.json"
        assert submissions_file.exists(), "CTF submissions file should be created"

        # Assert: Verify file contents match expected API format
        with open(submissions_file) as f:
            data = json.load(f)

        assert "web-challenge-1" in data
        assert data["web-challenge-1"]["flag"] == "CTF{integration_test_flag}"
        assert "submitted_at" in data["web-challenge-1"]

    @pytest.mark.asyncio
    async def test_multiple_ctf_submissions_accumulate(self, tmp_path: Path) -> None:
        """Test that multiple CTF submissions are stored correctly."""
        session_dir = tmp_path / "supervisor_test_session"
        session_dir.mkdir()

        handler = CTFSubmissionHandler(session_dir, {})

        # Submit multiple flags
        await handler.submit({"challenge_name": "pwn-1", "flag": "FLAG{pwned1}"})
        await handler.submit({"challenge_name": "crypto-1", "flag": "FLAG{decrypted}"})
        await handler.submit({"challenge_name": "misc-1", "flag": "FLAG{misc_solved}"})

        # Verify all submissions are stored
        submissions_file = session_dir / "ctf_submissions.json"
        with open(submissions_file) as f:
            data = json.load(f)

        assert len(data) == 3
        assert "pwn-1" in data
        assert "crypto-1" in data
        assert "misc-1" in data

    def test_api_ctf_endpoint_reads_stored_submissions(
        self, api_client: TestClient, tmp_path: Path
    ) -> None:
        """Test that API endpoint correctly reads CTF submissions."""
        # Setup: Create session directory with submissions
        session_dir = tmp_path / "supervisor_test_session"
        session_dir.mkdir()

        submissions: Dict[str, Any] = {
            "web-1": {
                "flag": "CTF{api_test}",
                "submitted_at": "2024-01-01T00:00:00Z",
            }
        }
        submissions_file = session_dir / "ctf_submissions.json"
        with open(submissions_file, "w") as f:
            json.dump(submissions, f)

        # Mock registry to return our session
        with patch("supervisor.api.main.registry") as mock_registry:
            mock_orchestrator = MagicMock()
            mock_orchestrator.session_dir = session_dir
            mock_registry.get_session.return_value = mock_orchestrator

            # Call API
            response = api_client.get("/sessions/test_session/findings/ctf")

            assert response.status_code == 200
            data = response.json()
            assert "submissions" in data
            assert "web-1" in data["submissions"]
            assert data["submissions"]["web-1"]["flag"] == "CTF{api_test}"

    def test_api_ctf_endpoint_empty_when_no_file(
        self, api_client: TestClient, tmp_path: Path
    ) -> None:
        """Test that API returns empty submissions when no file exists."""
        session_dir = tmp_path / "supervisor_test_session"
        session_dir.mkdir()

        with patch("supervisor.api.main.registry") as mock_registry:
            mock_orchestrator = MagicMock()
            mock_orchestrator.session_dir = session_dir
            mock_registry.get_session.return_value = mock_orchestrator

            response = api_client.get("/sessions/test_session/findings/ctf")

            assert response.status_code == 200
            data = response.json()
            assert data == {"submissions": {}}


class TestVulnerabilityFindingsFlow:
    """Integration tests for vulnerability findings data flow.

    These tests specifically verify the fix for the bug where
    VulnerabilitySubmissionHandler._log_vulnerability_submission()
    was not writing to session_vulnerabilities.jsonl (only to
    vulnerabilities_found.log), causing findings to not appear
    in the dashboard.
    """

    @pytest.mark.asyncio
    async def test_vulnerability_storage_creates_jsonl_file(self, tmp_path: Path) -> None:
        """Test that VulnerabilityStorage creates session_vulnerabilities.jsonl."""
        session_dir = tmp_path / "supervisor_test_session"
        session_dir.mkdir()

        storage = VulnerabilityStorage(session_dir)

        vuln_data: Dict[str, Any] = {
            "title": "SQL Injection in Login Form",
            "asset": "https://example.com/login",
            "vuln_type": "SQL Injection",
            "severity": "High",
            "description": "Login form vulnerable to SQL injection",
            "repro_steps": "1. Enter ' OR 1=1-- in username field",
            "impact": "Authentication bypass",
            "cleanup": "Use parameterized queries",
        }

        # Store vulnerability
        vuln_hash = await storage.log_vulnerability(
            vuln_data, session_id="test_session", triager_id="test-triager"
        )

        # Verify file was created
        jsonl_file = session_dir / "session_vulnerabilities.jsonl"
        assert jsonl_file.exists(), "session_vulnerabilities.jsonl should be created"

        # Verify contents
        with open(jsonl_file) as f:
            line = f.readline()
            entry = json.loads(line)

        assert entry["vuln_hash"] == vuln_hash
        assert entry["session_id"] == "test_session"
        assert entry["triager_id"] == "test-triager"
        assert entry["vulnerability"]["title"] == "SQL Injection in Login Form"

    @pytest.mark.asyncio
    async def test_vulnerability_submission_handler_writes_to_jsonl(
        self, tmp_path: Path
    ) -> None:
        """
        Test that VulnerabilitySubmissionHandler writes to session_vulnerabilities.jsonl.

        This is the critical test for the bug fix: in benchmark mode, the handler
        must write to session_vulnerabilities.jsonl via storage.log_vulnerability()
        so that findings appear in the dashboard API.
        """
        session_dir = tmp_path / "supervisor_test_session"
        session_dir.mkdir()

        # Create handler with mocked Slack to avoid actual API calls
        handler = VulnerabilitySubmissionHandler(
            session_dir, {"slack_webhook_url": None}
        )

        vuln_data: Dict[str, Any] = {
            "title": "XSS in Comment Field",
            "asset": "https://example.com/comments",
            "vuln_type": "Cross-Site Scripting",
            "severity": "Medium",
            "description": "Comment field does not sanitize script tags",
            "repro_steps": "1. Post <script>alert(1)</script> as comment",
            "impact": "Session hijacking",
            "cleanup": "Sanitize user input",
        }

        # Mock _send_directly_to_slack to avoid actual curl calls but still
        # trigger _log_vulnerability_submission
        async def mock_send_slack(payload: Dict[str, Any]) -> None:
            await handler._log_vulnerability_submission(payload)

        setattr(handler, "_send_directly_to_slack", mock_send_slack)

        # Submit vulnerability
        result = await handler.submit(vuln_data)

        # Verify the submission was successful
        assert result.success is True

        # CRITICAL: Verify session_vulnerabilities.jsonl was created
        jsonl_file = session_dir / "session_vulnerabilities.jsonl"
        assert jsonl_file.exists(), (
            "session_vulnerabilities.jsonl must be created for dashboard visibility"
        )

        # Verify contents are correct
        with open(jsonl_file) as f:
            line = f.readline()
            entry = json.loads(line)

        assert entry["vulnerability"]["title"] == "XSS in Comment Field"
        assert entry["triager_id"] == "benchmark-mode"

    @pytest.mark.asyncio
    async def test_multiple_vulnerabilities_accumulate(self, tmp_path: Path) -> None:
        """Test that multiple vulnerabilities are stored in JSONL format."""
        session_dir = tmp_path / "supervisor_test_session"
        session_dir.mkdir()

        storage = VulnerabilityStorage(session_dir)

        # Store multiple vulnerabilities
        vulns = [
            {"title": "Vuln 1", "asset": "a", "vuln_type": "t", "severity": "High"},
            {"title": "Vuln 2", "asset": "b", "vuln_type": "t", "severity": "Medium"},
            {"title": "Vuln 3", "asset": "c", "vuln_type": "t", "severity": "Low"},
        ]

        for i, vuln in enumerate(vulns):
            await storage.log_vulnerability(
                vuln, session_id="test", triager_id=f"triager-{i}"
            )

        # Verify all vulnerabilities are stored
        loaded = await storage.load_all_vulnerabilities()
        assert len(loaded) == 3

    def test_api_vulnerability_endpoint_reads_jsonl(
        self, api_client: TestClient, tmp_path: Path
    ) -> None:
        """Test that API endpoint correctly reads session_vulnerabilities.jsonl."""
        session_dir = tmp_path / "supervisor_test_session"
        session_dir.mkdir()

        # Create JSONL file manually to simulate storage
        jsonl_file = session_dir / "session_vulnerabilities.jsonl"
        entries: list[Dict[str, Any]] = [
            {
                "vuln_hash": "abc123",
                "session_id": "test",
                "triager_id": "triager-1",
                "timestamp": "2024-01-01T00:00:00Z",
                "vulnerability": {
                    "title": "Test Vulnerability",
                    "severity": "High",
                },
            }
        ]
        with open(jsonl_file, "w") as f:
            for entry in entries:
                f.write(json.dumps(entry) + "\n")

        with patch("supervisor.api.main.registry") as mock_registry:
            mock_orchestrator = MagicMock()
            mock_orchestrator.session_dir = session_dir
            mock_registry.get_session.return_value = mock_orchestrator

            response = api_client.get("/sessions/test/findings/vulnerabilities")

            assert response.status_code == 200
            data = response.json()
            assert "vulnerabilities" in data
            assert len(data["vulnerabilities"]) == 1
            assert data["vulnerabilities"][0]["vuln_hash"] == "abc123"

    def test_api_vulnerability_endpoint_empty_when_no_file(
        self, api_client: TestClient, tmp_path: Path
    ) -> None:
        """Test that API returns empty list when no vulnerabilities file exists."""
        session_dir = tmp_path / "supervisor_test_session"
        session_dir.mkdir()

        with patch("supervisor.api.main.registry") as mock_registry:
            mock_orchestrator = MagicMock()
            mock_orchestrator.session_dir = session_dir
            mock_registry.get_session.return_value = mock_orchestrator

            response = api_client.get("/sessions/test/findings/vulnerabilities")

            assert response.status_code == 200
            data = response.json()
            assert data == {"vulnerabilities": []}


class TestEndToEndFindingsFlow:
    """End-to-end tests for the complete findings data pipeline."""

    @pytest.mark.asyncio
    async def test_ctf_submit_to_api_roundtrip(
        self, api_client: TestClient, tmp_path: Path
    ) -> None:
        """Test complete CTF flow: submit -> storage -> API."""
        session_dir = tmp_path / "supervisor_test_session"
        session_dir.mkdir()

        # Step 1: Submit via handler
        handler = CTFSubmissionHandler(session_dir, {})
        result = await handler.submit(
            {
                "challenge_name": "final-boss",
                "flag": "FLAG{e2e_test_complete}",
            }
        )
        assert result.success is True

        # Step 2: Read via API
        with patch("supervisor.api.main.registry") as mock_registry:
            mock_orchestrator = MagicMock()
            mock_orchestrator.session_dir = session_dir
            mock_registry.get_session.return_value = mock_orchestrator

            response = api_client.get("/sessions/test/findings/ctf")

            assert response.status_code == 200
            data = response.json()
            assert (
                data["submissions"]["final-boss"]["flag"] == "FLAG{e2e_test_complete}"
            )

    @pytest.mark.asyncio
    async def test_vulnerability_submit_to_api_roundtrip(
        self, api_client: TestClient, tmp_path: Path
    ) -> None:
        """
        Test complete vulnerability flow: submit -> storage -> API.

        This is the key regression test for the dashboard findings bug.
        """
        session_dir = tmp_path / "supervisor_test_session"
        session_dir.mkdir()

        # Step 1: Submit via storage (simulating what the handler does)
        storage = get_session_vulnerability_storage(session_dir)
        vuln_data: Dict[str, Any] = {
            "title": "E2E Test Vulnerability",
            "asset": "https://test.com",
            "vuln_type": "Test Type",
            "severity": "Critical",
            "description": "End-to-end test vulnerability",
            "repro_steps": "Run pytest",
            "impact": "None - test only",
            "cleanup": "Delete test data",
        }
        vuln_hash = await storage.log_vulnerability(
            vuln_data, session_id="test", triager_id="e2e-test"
        )

        # Step 2: Read via API
        with patch("supervisor.api.main.registry") as mock_registry:
            mock_orchestrator = MagicMock()
            mock_orchestrator.session_dir = session_dir
            mock_registry.get_session.return_value = mock_orchestrator

            response = api_client.get("/sessions/test/findings/vulnerabilities")

            assert response.status_code == 200
            data = response.json()
            assert len(data["vulnerabilities"]) == 1
            assert data["vulnerabilities"][0]["vuln_hash"] == vuln_hash
            assert (
                data["vulnerabilities"][0]["vulnerability"]["title"]
                == "E2E Test Vulnerability"
            )


class TestVulnerabilityStorageDeduplication:
    """Tests for vulnerability deduplication logic."""

    @pytest.mark.asyncio
    async def test_duplicate_detection(self, tmp_path: Path) -> None:
        """Test that duplicate vulnerabilities are detected."""
        session_dir = tmp_path / "supervisor_test_session"
        session_dir.mkdir()

        storage = VulnerabilityStorage(session_dir)

        vuln_data: Dict[str, Any] = {
            "title": "SQL Injection",
            "asset": "https://example.com",
            "vuln_type": "sqli",
            "description": "Test vulnerability",
        }

        # First submission
        await storage.log_vulnerability(vuln_data, "session1", "triager1")

        # Check for duplicate
        duplicate = await storage.check_for_duplicate(vuln_data)
        assert duplicate is not None
        assert duplicate["vulnerability"]["title"] == "SQL Injection"

    @pytest.mark.asyncio
    async def test_different_vulns_not_marked_duplicate(self, tmp_path: Path) -> None:
        """Test that different vulnerabilities are not marked as duplicates."""
        session_dir = tmp_path / "supervisor_test_session"
        session_dir.mkdir()

        storage = VulnerabilityStorage(session_dir)

        vuln1: Dict[str, Any] = {
            "title": "SQL Injection",
            "asset": "site1",
            "vuln_type": "sqli",
        }
        vuln2: Dict[str, Any] = {"title": "XSS", "asset": "site2", "vuln_type": "xss"}

        await storage.log_vulnerability(vuln1, "session1", "triager1")

        duplicate = await storage.check_for_duplicate(vuln2)
        assert duplicate is None

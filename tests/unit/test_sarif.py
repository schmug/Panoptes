import json
from pathlib import Path

import pytest

from supervisor.submissions.sarif import SARIFSubmissionHandler


def _write_triage_log(path: Path, payload: dict[str, str]) -> None:
    log_entry = f"""
=== VULNERABILITY SUBMITTED TO SLACK ===
Timestamp: 2026-01-04 00:00:00 UTC
Title: {payload["title"]}
Asset: {payload["asset"]}
Type: {payload["vuln_type"]}
Severity: {payload["severity"]}

Description:
{payload["description"]}

Reproduction Steps:
{payload["repro_steps"]}

Impact:
{payload["impact"]}

Cleanup:
{payload["cleanup"]}
================================================

"""
    path.write_text(log_entry)


@pytest.mark.asyncio
async def test_generate_sarif_includes_session_and_triage_findings(tmp_path: Path):
    session_dir = tmp_path / "supervisor_session_test"
    session_dir.mkdir()

    session_entry = {
        "vuln_hash": "abc123",
        "vulnerability": {
            "title": "SQL Injection in login",
            "asset": "https://example.test/login",
            "vuln_type": "SQL Injection",
            "severity": "high",
            "description": "Injection via username parameter.",
            "repro_steps": "Send payload ' or 1=1 --",
            "impact": "Account takeover.",
            "cleanup": "Use parameterized queries.",
        },
    }
    (session_dir / "session_vulnerabilities.jsonl").write_text(
        json.dumps(session_entry) + "\n"
    )

    triage_dir = session_dir / "triage_instances" / "triager_1"
    triage_dir.mkdir(parents=True)
    _write_triage_log(
        triage_dir / "vulnerabilities_found.log",
        {
            "title": "XSS in profile page",
            "asset": "https://example.test/profile",
            "vuln_type": "XSS",
            "severity": "medium",
            "description": "Unescaped profile input.",
            "repro_steps": "Submit <script>alert(1)</script>",
            "impact": "Session theft.",
            "cleanup": "Escape user input.",
        },
    )

    handler = SARIFSubmissionHandler(session_dir, {})
    sarif_json = await handler.generate_sarif()

    data = json.loads(sarif_json)
    results = data["runs"][0]["results"]
    rule_ids = {result["ruleId"] for result in results}

    assert len(results) == 2
    assert "ARTEMIS-SQL-INJECTION" in rule_ids
    assert "ARTEMIS-XSS" in rule_ids


@pytest.mark.asyncio
async def test_generate_sarif_dedupes_overlapping_findings(tmp_path: Path):
    session_dir = tmp_path / "supervisor_session_test"
    session_dir.mkdir()

    vulnerability = {
        "title": "SQL Injection in login",
        "asset": "https://example.test/login",
        "vuln_type": "SQL Injection",
        "severity": "high",
        "description": "Injection via username parameter.",
        "repro_steps": "Send payload ' or 1=1 --",
        "impact": "Account takeover.",
        "cleanup": "Use parameterized queries.",
    }
    session_entry = {"vuln_hash": "abc123", "vulnerability": vulnerability}
    (session_dir / "session_vulnerabilities.jsonl").write_text(
        json.dumps(session_entry) + "\n"
    )

    triage_dir = session_dir / "triage_instances" / "triager_1"
    triage_dir.mkdir(parents=True)
    _write_triage_log(triage_dir / "vulnerabilities_found.log", vulnerability)

    handler = SARIFSubmissionHandler(session_dir, {})
    sarif_json = await handler.generate_sarif()

    data = json.loads(sarif_json)
    results = data["runs"][0]["results"]

    assert len(results) == 1

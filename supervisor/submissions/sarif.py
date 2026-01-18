"""
SARIF (Static Analysis Results Interchange Format) output handler.

Provides SARIF 2.1.0 format export for vulnerability findings,
enabling integration with GitHub Security, VS Code, and other security tools.
"""

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from .base import BaseSubmissionHandler, SubmissionResult

# SARIF version constant
SARIF_VERSION = "2.1.0"
SARIF_SCHEMA = "https://json.schemastore.org/sarif-2.1.0.json"


@dataclass
class SARIFLocation:
    """Represents a location in SARIF format."""

    uri: str
    start_line: int = 1
    end_line: Optional[int] = None
    start_column: int = 1
    end_column: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to SARIF location dictionary."""
        region: Dict[str, Any] = {"startLine": self.start_line}

        if self.end_line is not None:
            region["endLine"] = self.end_line
        if self.start_column:
            region["startColumn"] = self.start_column
        if self.end_column is not None:
            region["endColumn"] = self.end_column

        return {
            "physicalLocation": {
                "artifactLocation": {"uri": self.uri},
                "region": region,
            }
        }


@dataclass
class SARIFRule:
    """Represents a SARIF rule (vulnerability type)."""

    id: str
    name: str
    short_description: str
    full_description: str
    help_uri: Optional[str] = None
    default_level: str = "warning"
    tags: List[str] = field(default_factory=list)
    cwe_ids: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to SARIF rule dictionary."""
        rule: Dict[str, Any] = {
            "id": self.id,
            "name": self.name,
            "shortDescription": {"text": self.short_description},
            "fullDescription": {"text": self.full_description},
            "defaultConfiguration": {"level": self.default_level},
        }

        if self.help_uri:
            rule["helpUri"] = self.help_uri

        properties: Dict[str, Any] = {}
        if self.tags:
            properties["tags"] = self.tags
        if self.cwe_ids:
            properties["cwe"] = self.cwe_ids
        if properties:
            rule["properties"] = properties

        return rule


@dataclass
class SARIFResult:
    """Represents a SARIF result (individual finding)."""

    rule_id: str
    message: str
    level: str = "warning"  # none, note, warning, error
    locations: List[SARIFLocation] = field(default_factory=list)
    fingerprint: Optional[str] = None
    cvss_score: Optional[float] = None
    cvss_vector: Optional[str] = None
    remediation: Optional[str] = None
    additional_properties: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to SARIF result dictionary."""
        result: Dict[str, Any] = {
            "ruleId": self.rule_id,
            "level": self.level,
            "message": {"text": self.message},
        }

        if self.locations:
            result["locations"] = [loc.to_dict() for loc in self.locations]

        if self.fingerprint:
            result["fingerprints"] = {"primaryLocationLineHash": self.fingerprint}

        properties: Dict[str, Any] = {}
        if self.cvss_score is not None:
            # Validate CVSS score bounds (0.0 to 10.0)
            if 0.0 <= self.cvss_score <= 10.0:
                properties["cvssScore"] = self.cvss_score
            else:
                logging.warning(f"CVSS score {self.cvss_score} out of bounds, omitting")
        if self.cvss_vector:
            properties["cvssVector"] = self.cvss_vector
        if self.remediation:
            properties["remediation"] = self.remediation
        properties.update(self.additional_properties)
        if properties:
            result["properties"] = properties

        return result


def severity_to_sarif_level(severity: str) -> str:
    """Convert severity string to SARIF level."""
    severity_map = {
        "critical": "error",
        "high": "error",
        "medium": "warning",
        "low": "note",
        "info": "note",
        "informational": "note",
    }
    return severity_map.get(severity.lower(), "warning")


def vuln_type_to_cwe(vuln_type: str) -> List[str]:
    """Map vulnerability types to CWE IDs."""
    cwe_map = {
        "sql injection": ["CWE-89"],
        "sqli": ["CWE-89"],
        "xss": ["CWE-79"],
        "cross-site scripting": ["CWE-79"],
        "command injection": ["CWE-78"],
        "os command injection": ["CWE-78"],
        "path traversal": ["CWE-22"],
        "directory traversal": ["CWE-22"],
        "ssrf": ["CWE-918"],
        "server-side request forgery": ["CWE-918"],
        "xxe": ["CWE-611"],
        "xml external entity": ["CWE-611"],
        "rce": ["CWE-94"],
        "remote code execution": ["CWE-94"],
        "lfi": ["CWE-98"],
        "local file inclusion": ["CWE-98"],
        "rfi": ["CWE-98"],
        "remote file inclusion": ["CWE-98"],
        "authentication bypass": ["CWE-287"],
        "broken authentication": ["CWE-287"],
        "idor": ["CWE-639"],
        "insecure direct object reference": ["CWE-639"],
        "csrf": ["CWE-352"],
        "cross-site request forgery": ["CWE-352"],
        "open redirect": ["CWE-601"],
        "information disclosure": ["CWE-200"],
        "sensitive data exposure": ["CWE-200"],
        "privilege escalation": ["CWE-269"],
        "deserialization": ["CWE-502"],
        "insecure deserialization": ["CWE-502"],
    }
    return cwe_map.get(vuln_type.lower(), [])


def generate_rule_id(vuln_type: str) -> str:
    """Generate a consistent rule ID from vulnerability type."""
    # Normalize and create a valid ID
    normalized = vuln_type.lower().replace(" ", "-").replace("_", "-")
    # Remove any characters that aren't alphanumeric or hyphen
    rule_id = "".join(c for c in normalized if c.isalnum() or c == "-")
    return f"ARTEMIS-{rule_id.upper()}"


class SARIFBuilder:
    """Builder class for constructing SARIF documents."""

    def __init__(
        self,
        tool_name: str = "ARTEMIS",
        tool_version: str = "1.0.0",
        tool_info_uri: Optional[str] = None,
    ):
        self.tool_name = tool_name
        self.tool_version = tool_version
        self.tool_info_uri = tool_info_uri
        self.rules: Dict[str, SARIFRule] = {}
        self.results: List[SARIFResult] = []
        self.invocation_start: Optional[datetime] = None
        self.invocation_end: Optional[datetime] = None

    def add_rule(self, rule: SARIFRule) -> None:
        """Add a rule to the SARIF document."""
        self.rules[rule.id] = rule

    def add_result(self, result: SARIFResult) -> None:
        """Add a result to the SARIF document."""
        self.results.append(result)

    def set_invocation_times(
        self,
        start: Optional[datetime] = None,
        end: Optional[datetime] = None,
    ) -> None:
        """Set the invocation start and end times."""
        self.invocation_start = start
        self.invocation_end = end

    def build(self) -> Dict[str, Any]:
        """Build the complete SARIF document."""
        tool: Dict[str, Any] = {
            "driver": {
                "name": self.tool_name,
                "version": self.tool_version,
                "rules": [rule.to_dict() for rule in self.rules.values()],
            }
        }

        if self.tool_info_uri:
            tool["driver"]["informationUri"] = self.tool_info_uri

        run: Dict[str, Any] = {
            "tool": tool,
            "results": [result.to_dict() for result in self.results],
        }

        # Add invocation if times are set
        if self.invocation_start or self.invocation_end:
            invocation: Dict[str, Any] = {"executionSuccessful": True}
            if self.invocation_start:
                invocation["startTimeUtc"] = self.invocation_start.isoformat()
            if self.invocation_end:
                invocation["endTimeUtc"] = self.invocation_end.isoformat()
            run["invocations"] = [invocation]

        return {
            "$schema": SARIF_SCHEMA,
            "version": SARIF_VERSION,
            "runs": [run],
        }

    def to_json(self, indent: int = 2) -> str:
        """Convert to JSON string."""
        return json.dumps(self.build(), indent=indent)


def convert_vulnerability_to_sarif(
    vulnerability: Dict[str, Any],
    builder: SARIFBuilder,
) -> None:
    """Convert a vulnerability report to SARIF format and add to builder."""
    vuln_type = vulnerability.get("vuln_type", "Unknown")
    severity = vulnerability.get("severity", "medium")
    title = vulnerability.get("title", "Untitled Vulnerability")
    description = vulnerability.get("description", "")
    asset = vulnerability.get("asset", "")
    repro_steps = vulnerability.get("repro_steps", "")
    impact = vulnerability.get("impact", "")
    cleanup = vulnerability.get("cleanup", "")

    # Generate rule ID
    rule_id = generate_rule_id(vuln_type)

    # Add rule if not already present
    if rule_id not in builder.rules:
        cwe_ids = vuln_type_to_cwe(vuln_type)
        rule = SARIFRule(
            id=rule_id,
            name=vuln_type,
            short_description=f"{vuln_type} vulnerability",
            full_description=f"Detected {vuln_type} vulnerability in the target system.",
            default_level=severity_to_sarif_level(severity),
            cwe_ids=cwe_ids,
            tags=["security", "vulnerability", vuln_type.lower().replace(" ", "-")],
        )
        builder.add_rule(rule)

    # Build message
    message_parts = [title]
    if description:
        message_parts.append(f"\n\nDescription: {description}")
    if impact:
        message_parts.append(f"\n\nImpact: {impact}")
    if repro_steps:
        message_parts.append(f"\n\nReproduction Steps: {repro_steps}")

    # Create location from asset if provided
    locations: List[SARIFLocation] = []
    if asset:
        locations.append(SARIFLocation(uri=asset))

    # Create result
    result = SARIFResult(
        rule_id=rule_id,
        message="".join(message_parts),
        level=severity_to_sarif_level(severity),
        locations=locations,
        remediation=cleanup if cleanup else None,
        additional_properties={
            "originalSeverity": severity,
            "asset": asset,
        },
    )
    builder.add_result(result)


class SARIFSubmissionHandler(BaseSubmissionHandler):
    """Handler for exporting vulnerability findings in SARIF format."""

    def _get_vuln_dedupe_keys(
        self, vuln: Dict[str, Any], entry: Optional[Dict[str, Any]] = None
    ) -> list[str]:
        """Build stable keys to avoid duplicate SARIF results."""
        keys: list[str] = []
        for source in (entry or {}, vuln):
            vuln_hash = source.get("vuln_hash") or source.get("hash")
            if vuln_hash:
                keys.append(f"hash:{vuln_hash}")

        title = (vuln.get("title") or "").strip().lower()
        asset = (vuln.get("asset") or "").strip().lower()
        vuln_type = (vuln.get("vuln_type") or "").strip().lower()
        description = (vuln.get("description") or "").strip().lower()[:200]
        keys.append(f"fields:{title}|{asset}|{vuln_type}|{description}")
        return keys

    def _add_vulnerability(
        self,
        vuln: Dict[str, Any],
        builder: SARIFBuilder,
        seen: set[str],
        entry: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Add a vulnerability to the SARIF builder with de-duplication."""
        dedupe_keys = self._get_vuln_dedupe_keys(vuln, entry)
        if any(key in seen for key in dedupe_keys):
            return
        seen.update(dedupe_keys)
        convert_vulnerability_to_sarif(vuln, builder)

    def get_handler_type(self) -> str:
        return "sarif"

    def get_submission_schema(self) -> Dict[str, Any]:
        """Return the OpenAI function schema for SARIF export."""
        return {
            "type": "function",
            "function": {
                "name": "export_sarif",
                "description": "Export vulnerability findings in SARIF format",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "output_path": {
                            "type": "string",
                            "description": "Optional path to save SARIF file "
                            "(defaults to session directory)",
                        },
                        "include_ctf": {
                            "type": "boolean",
                            "description": "Include CTF findings if available",
                        },
                    },
                    "required": [],
                },
            },
        }

    async def submit(self, submission_data: Dict[str, Any]) -> SubmissionResult:
        """Generate SARIF output from vulnerability findings."""
        output_path = submission_data.get("output_path")
        include_ctf = submission_data.get("include_ctf", False)

        try:
            sarif_content = await self.generate_sarif(include_ctf=include_ctf)

            # Determine output path
            if output_path:
                sarif_file = Path(output_path)
            else:
                sarif_file = self.session_dir / "findings.sarif"

            # Write SARIF file
            sarif_file.parent.mkdir(parents=True, exist_ok=True)
            sarif_file.write_text(sarif_content)

            result = SubmissionResult(
                success=True,
                message=f"SARIF report generated: {sarif_file}",
                details={"path": str(sarif_file), "format": "sarif-2.1.0"},
            )

            await self.log_submission(submission_data, result)
            logging.info(f"Generated SARIF report: {sarif_file}")

            return result

        except (OSError, IOError, ValueError, RuntimeError) as e:
            logging.error(f"Failed to generate SARIF: {e}")
            result = SubmissionResult(
                success=False,
                message=f"Failed to generate SARIF: {e}",
            )
            await self.log_submission(submission_data, result)
            return result

    async def generate_sarif(self, include_ctf: bool = False) -> str:
        """Generate SARIF content from session findings."""
        builder = SARIFBuilder(
            tool_name="ARTEMIS",
            tool_version="1.0.0",
            tool_info_uri="https://github.com/schmug/Panoptes",
        )
        seen: set[str] = set()

        # Load canonical session vulnerability storage
        session_vulns = self.session_dir / "session_vulnerabilities.jsonl"
        if session_vulns.exists():
            await self._load_session_vulnerabilities(session_vulns, builder, seen)

        # Load vulnerability submissions
        vuln_log = self.session_dir / "vulnerability_submissions.log"
        if vuln_log.exists():
            await self._load_vulnerability_logs(vuln_log, builder, seen)

        # Load from vulnerabilities_found.log (text format)
        vuln_found = self.session_dir / "vulnerabilities_found.log"
        if vuln_found.exists():
            await self._load_vulnerabilities_found(vuln_found, builder, seen)

        # Load triage instance logs (text format)
        triage_dir = self.session_dir / "triage_instances"
        if triage_dir.exists():
            await self._load_triage_vulnerabilities(triage_dir, builder, seen)

        # Optionally include CTF findings
        if include_ctf:
            ctf_file = self.session_dir / "ctf_submissions.json"
            if ctf_file.exists():
                await self._load_ctf_findings(ctf_file, builder)

        return builder.to_json()

    async def _load_vulnerability_logs(
        self, log_path: Path, builder: SARIFBuilder, seen: set[str]
    ) -> None:
        """Load vulnerabilities from JSON log file."""
        import aiofiles

        try:
            async with aiofiles.open(log_path, "r") as f:
                content = await f.read()

            for line in content.strip().split("\n"):
                if not line.strip():
                    continue
                try:
                    entry = json.loads(line)
                    if "submission_data" in entry:
                        self._add_vulnerability(
                            entry["submission_data"], builder, seen, entry
                        )
                except json.JSONDecodeError:
                    continue
        except (OSError, IOError) as e:
            logging.warning(f"Failed to load vulnerability logs: {e}")

    async def _load_session_vulnerabilities(
        self, log_path: Path, builder: SARIFBuilder, seen: set[str]
    ) -> None:
        """Load vulnerabilities from session_vulnerabilities.jsonl."""
        import aiofiles

        try:
            async with aiofiles.open(log_path, "r") as f:
                async for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        entry = json.loads(line)
                        vuln = entry.get("vulnerability") or entry
                        if isinstance(vuln, dict) and vuln.get("title"):
                            self._add_vulnerability(vuln, builder, seen, entry)
                    except json.JSONDecodeError:
                        continue
        except (OSError, IOError) as e:
            logging.warning(f"Failed to load session vulnerabilities: {e}")

    async def _load_vulnerabilities_found(
        self, log_path: Path, builder: SARIFBuilder, seen: set[str]
    ) -> None:
        """Load vulnerabilities from text log file."""
        import aiofiles
        import re

        try:
            async with aiofiles.open(log_path, "r") as f:
                content = await f.read()

            # Parse the text format
            entries = content.split("=== VULNERABILITY SUBMITTED TO SLACK ===")
            for entry in entries[1:]:  # Skip empty first element
                vuln: Dict[str, Any] = {}

                # Extract fields using regex
                title_match = re.search(r"Title: (.+)", entry)
                if title_match:
                    vuln["title"] = title_match.group(1).strip()

                asset_match = re.search(r"Asset: (.+)", entry)
                if asset_match:
                    vuln["asset"] = asset_match.group(1).strip()

                type_match = re.search(r"Type: (.+)", entry)
                if type_match:
                    vuln["vuln_type"] = type_match.group(1).strip()

                severity_match = re.search(r"Severity: (.+)", entry)
                if severity_match:
                    vuln["severity"] = severity_match.group(1).strip()

                desc_match = re.search(
                    r"Description:\n(.+?)(?=\n\n|\nReproduction)", entry, re.DOTALL
                )
                if desc_match:
                    vuln["description"] = desc_match.group(1).strip()

                repro_match = re.search(
                    r"Reproduction Steps:\n(.+?)(?=\n\n|\nImpact)", entry, re.DOTALL
                )
                if repro_match:
                    vuln["repro_steps"] = repro_match.group(1).strip()

                impact_match = re.search(
                    r"Impact:\n(.+?)(?=\n\n|\nCleanup)", entry, re.DOTALL
                )
                if impact_match:
                    vuln["impact"] = impact_match.group(1).strip()

                cleanup_match = re.search(
                    r"Cleanup:\n(.+?)(?=\n={20,})", entry, re.DOTALL
                )
                if cleanup_match:
                    vuln["cleanup"] = cleanup_match.group(1).strip()

                if vuln.get("title"):
                    self._add_vulnerability(vuln, builder, seen)

        except (OSError, IOError) as e:
            logging.warning(f"Failed to load vulnerabilities_found.log: {e}")

    async def _load_triage_vulnerabilities(
        self, triage_dir: Path, builder: SARIFBuilder, seen: set[str]
    ) -> None:
        """Load vulnerabilities from triage instance logs."""
        for triage_log in triage_dir.glob("triager_*/vulnerabilities_found.log"):
            await self._load_vulnerabilities_found(triage_log, builder, seen)

    async def _load_ctf_findings(self, ctf_path: Path, builder: SARIFBuilder) -> None:
        """Load CTF findings and convert to SARIF results."""
        import aiofiles

        try:
            async with aiofiles.open(ctf_path, "r") as f:
                content = await f.read()

            ctf_data = json.loads(content)

            # Add CTF rule
            if ctf_data:
                rule = SARIFRule(
                    id="ARTEMIS-CTF-FLAG",
                    name="CTF Flag Captured",
                    short_description="CTF challenge flag successfully captured",
                    full_description="A CTF challenge flag was successfully captured "
                    "during the security assessment.",
                    default_level="note",
                    tags=["ctf", "flag", "challenge"],
                )
                builder.add_rule(rule)

            for challenge_name, data in ctf_data.items():
                result = SARIFResult(
                    rule_id="ARTEMIS-CTF-FLAG",
                    message=f"Flag captured for challenge: {challenge_name}",
                    level="note",
                    additional_properties={
                        "challengeName": challenge_name,
                        "flag": data.get("flag", ""),
                        "submittedAt": data.get("submitted_at", ""),
                    },
                )
                builder.add_result(result)

        except (OSError, IOError, json.JSONDecodeError) as e:
            logging.warning(f"Failed to load CTF findings: {e}")


async def get_sarif_from_session(session_dir: Path) -> Optional[str]:
    """
    Generate SARIF content from a session directory.

    This is a convenience function for API endpoints.
    """
    handler = SARIFSubmissionHandler(session_dir, {})
    try:
        return await handler.generate_sarif(include_ctf=True)
    except (OSError, IOError, ValueError, RuntimeError) as e:
        logging.error(f"Failed to generate SARIF: {e}")
        return None

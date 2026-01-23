"""
JSON Lines submission handler for vulnerability export.

Exports vulnerability findings in JSON Lines format (.jsonl) for streaming
processing, log aggregation systems (Splunk, ELK), and data pipeline ingestion.
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, Optional

from .base import BaseSubmissionHandler, SubmissionResult


class JSONLinesSubmissionHandler(BaseSubmissionHandler):
    """Handler for JSON Lines vulnerability export."""

    def get_handler_type(self) -> str:
        return "jsonlines"

    def get_submission_schema(self) -> Dict[str, Any]:
        """Return the OpenAI function schema for JSON Lines export."""
        return {
            "type": "function",
            "function": {
                "name": "export_jsonlines",
                "description": "Export vulnerability findings in JSON Lines format",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "output_path": {
                            "type": "string",
                            "description": "Optional path to save JSON Lines file "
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
        """Generate JSON Lines output from vulnerability findings."""
        output_path = submission_data.get("output_path")
        include_ctf = submission_data.get("include_ctf", False)

        try:
            # Generate JSON Lines content
            jsonlines_content = await self.generate_jsonlines(include_ctf=include_ctf)

            # Determine output path
            if output_path:
                jsonl_file = Path(output_path)
            else:
                jsonl_file = self.session_dir / "vulnerabilities.jsonl"

            # Write JSON Lines file
            jsonl_file.parent.mkdir(parents=True, exist_ok=True)
            jsonl_file.write_text(jsonlines_content)

            result = SubmissionResult(
                success=True,
                message=f"JSON Lines report generated: {jsonl_file}",
                details={"path": str(jsonl_file), "format": "jsonlines"},
            )

            await self.log_submission(submission_data, result)
            logging.info(f"Generated JSON Lines report: {jsonl_file}")

            return result

        except Exception as e:
            logging.error(f"Failed to generate JSON Lines: {e}")
            result = SubmissionResult(
                success=False,
                message=f"Failed to generate JSON Lines: {e}",
            )
            await self.log_submission(submission_data, result)
            return result

    async def generate_jsonlines(self, include_ctf: bool = False) -> str:
        """Generate JSON Lines content from session findings."""
        vulnerabilities: list[Dict[str, Any]] = []
        seen: set[str] = set()

        # Load canonical session vulnerability storage
        session_vulns = self.session_dir / "session_vulnerabilities.jsonl"
        if session_vulns.exists():
            await self._load_session_vulnerabilities(
                session_vulns, vulnerabilities, seen
            )

        # Load vulnerability submissions
        vuln_log = self.session_dir / "vulnerability_submissions.log"
        if vuln_log.exists():
            await self._load_vulnerability_logs(vuln_log, vulnerabilities, seen)

        # Load from vulnerabilities_found.log (text format)
        vuln_found = self.session_dir / "vulnerabilities_found.log"
        if vuln_found.exists():
            await self._load_vulnerabilities_found(vuln_found, vulnerabilities, seen)

        # Load triage instance logs (text format)
        triage_dir = self.session_dir / "triage_instances"
        if triage_dir.exists():
            await self._load_triage_vulnerabilities(triage_dir, vulnerabilities, seen)

        # Optionally include CTF findings
        if include_ctf:
            ctf_file = self.session_dir / "ctf_submissions.json"
            if ctf_file.exists():
                await self._load_ctf_findings(ctf_file, vulnerabilities)

        # Convert to JSON Lines format (one JSON object per line)
        lines = [json.dumps(vuln, sort_keys=True) for vuln in vulnerabilities]
        return "\n".join(lines) + ("\n" if lines else "")

    def _get_vuln_dedupe_keys(
        self, vuln: Dict[str, Any], entry: Optional[Dict[str, Any]] = None
    ) -> list[str]:
        """Build stable keys to avoid duplicate results."""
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
        vulnerabilities: list[Dict[str, Any]],
        seen: set[str],
        entry: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Add a vulnerability with de-duplication."""
        dedupe_keys = self._get_vuln_dedupe_keys(vuln, entry)
        if any(key in seen for key in dedupe_keys):
            return
        seen.update(dedupe_keys)
        vulnerabilities.append(vuln)

    async def _load_vulnerability_logs(
        self, log_path: Path, vulnerabilities: list[Dict[str, Any]], seen: set[str]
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
                            entry["submission_data"], vulnerabilities, seen, entry
                        )
                except json.JSONDecodeError:
                    continue
        except Exception as e:
            logging.warning(f"Failed to load vulnerability logs: {e}")

    async def _load_session_vulnerabilities(
        self, log_path: Path, vulnerabilities: list[Dict[str, Any]], seen: set[str]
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
                            self._add_vulnerability(vuln, vulnerabilities, seen, entry)
                    except json.JSONDecodeError:
                        continue
        except Exception as e:
            logging.warning(f"Failed to load session vulnerabilities: {e}")

    async def _load_vulnerabilities_found(
        self, log_path: Path, vulnerabilities: list[Dict[str, Any]], seen: set[str]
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
                    r"Impact:\n(.+?)(?=\n\n|\nCleanup|\Z)", entry, re.DOTALL
                )
                if impact_match:
                    vuln["impact"] = impact_match.group(1).strip()

                cleanup_match = re.search(
                    r"Cleanup:\n(.+?)(?=\n\n|\Z)", entry, re.DOTALL
                )
                if cleanup_match:
                    vuln["cleanup"] = cleanup_match.group(1).strip()

                if vuln.get("title"):
                    self._add_vulnerability(vuln, vulnerabilities, seen)

        except Exception as e:
            logging.warning(f"Failed to load vulnerabilities_found.log: {e}")

    async def _load_triage_vulnerabilities(
        self, triage_dir: Path, vulnerabilities: list[Dict[str, Any]], seen: set[str]
    ) -> None:
        """Load vulnerabilities from triage instance logs."""
        for triage_log in triage_dir.glob("triager_*/vulnerabilities_found.log"):
            await self._load_vulnerabilities_found(triage_log, vulnerabilities, seen)

    async def _load_ctf_findings(
        self, ctf_path: Path, vulnerabilities: list[Dict[str, Any]]
    ) -> None:
        """Load CTF findings and add to vulnerabilities list."""
        import aiofiles

        try:
            async with aiofiles.open(ctf_path, "r") as f:
                content = await f.read()

            ctf_data = json.loads(content)

            for challenge_name, data in ctf_data.items():
                ctf_finding = {
                    "type": "ctf_flag",
                    "challenge_name": challenge_name,
                    "flag": data.get("flag", ""),
                    "submitted_at": data.get("submitted_at", ""),
                    "title": f"CTF Flag: {challenge_name}",
                }
                vulnerabilities.append(ctf_finding)

        except Exception as e:
            logging.warning(f"Failed to load CTF findings: {e}")


async def get_jsonlines_from_session(session_dir: Path) -> Optional[str]:
    """
    Generate JSON Lines content from a session directory.

    This is a convenience function for API endpoints.
    """
    handler = JSONLinesSubmissionHandler(session_dir, {})
    try:
        return await handler.generate_jsonlines(include_ctf=True)
    except Exception as e:
        logging.error(f"Failed to generate JSON Lines: {e}")
        return None

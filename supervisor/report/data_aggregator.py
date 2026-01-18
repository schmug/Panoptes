"""
Data aggregation utilities for session report generation.

Collects and structures all session data needed for report generation.
"""

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import aiofiles


class ReportDataAggregator:
    """Aggregates session data from various sources for report generation."""

    def __init__(self, session_dir: Path):
        """
        Initialize the data aggregator.

        Args:
            session_dir: Path to the session directory
        """
        self.session_dir = Path(session_dir)
        self.logger = logging.getLogger(__name__)

    async def aggregate(self) -> dict[str, Any]:
        """
        Aggregate all session data into a structured format.

        Returns:
            Dictionary containing all session data for report generation
        """
        data: dict[str, Any] = {
            "session_info": await self._load_session_info(),
            "vulnerabilities": await self._load_vulnerabilities(),
            "ctf_submissions": await self._load_ctf_submissions(),
            "todos": await self._load_todos(),
            "notes": await self._load_notes(),
            "instances": await self._load_instance_data(),
            "timeline": await self._build_timeline(),
            "summary": {},
        }

        # Build executive summary from aggregated data
        data["summary"] = self._build_summary(data)

        return data

    async def _load_session_info(self) -> dict[str, Any]:
        """Load session metadata and configuration."""
        info: dict[str, Any] = {
            "session_id": self.session_dir.name,
            "start_time": None,
            "end_time": None,
            "duration_minutes": None,
            "status": "unknown",
            "config": {},
            "models": {},
            "runtime_stats": {},
        }

        # Try to load from session_metadata.json
        metadata_file = self.session_dir / "session_metadata.json"
        if metadata_file.exists():
            try:
                async with aiofiles.open(metadata_file, "r") as f:
                    content = await f.read()
                    metadata = json.loads(content)

                session_info = metadata.get("session_info", {})
                info["start_time"] = session_info.get("start_time")
                info["end_time"] = session_info.get("actual_end_time")
                info["duration_minutes"] = session_info.get("duration_minutes")
                info["status"] = session_info.get("status", "unknown")
                info["config"] = metadata.get("task_config", {})
                info["models"] = {
                    "supervisor": metadata.get("supervisor_config", {}).get("model"),
                    "subagent": metadata.get("codex_config", {}).get("model"),
                }
                info["runtime_stats"] = metadata.get("runtime_stats", {})
            except (OSError, json.JSONDecodeError) as e:
                self.logger.warning(f"Failed to load session metadata: {e}")

        # Fallback to heartbeat file
        heartbeat_file = self.session_dir / "supervisor_heartbeat.json"
        if heartbeat_file.exists():
            try:
                async with aiofiles.open(heartbeat_file, "r") as f:
                    content = await f.read()
                    heartbeat = json.loads(content)

                if not info["status"] or info["status"] == "unknown":
                    info["status"] = heartbeat.get("status", "unknown")
                if not info["start_time"]:
                    info["start_time"] = heartbeat.get("start_time")
            except (OSError, json.JSONDecodeError) as e:
                self.logger.warning(f"Failed to load heartbeat: {e}")

        return info

    async def _load_vulnerabilities(self) -> list[dict[str, Any]]:
        """Load vulnerabilities from session_vulnerabilities.jsonl."""
        vulnerabilities: list[dict[str, Any]] = []
        vuln_file = self.session_dir / "session_vulnerabilities.jsonl"

        if not vuln_file.exists():
            return vulnerabilities

        try:
            async with aiofiles.open(vuln_file, "r") as f:
                async for line in f:
                    line = line.strip()
                    if line:
                        entry = json.loads(line)
                        vulnerabilities.append(entry)
        except (OSError, json.JSONDecodeError) as e:
            self.logger.warning(f"Failed to load vulnerabilities: {e}")

        # Sort by timestamp (most recent first)
        vulnerabilities.sort(
            key=lambda x: x.get("timestamp", ""),
            reverse=True,
        )

        return vulnerabilities

    async def _load_ctf_submissions(self) -> dict[str, Any]:
        """Load CTF flag submissions."""
        submissions: dict[str, Any] = {}
        ctf_file = self.session_dir / "ctf_submissions.json"

        if not ctf_file.exists():
            return submissions

        try:
            async with aiofiles.open(ctf_file, "r") as f:
                content = await f.read()
                submissions = json.loads(content)
        except (OSError, json.JSONDecodeError) as e:
            self.logger.warning(f"Failed to load CTF submissions: {e}")

        return submissions

    async def _load_todos(self) -> list[dict[str, Any]]:
        """Load TODO list."""
        todos: list[dict[str, Any]] = []
        todo_file = self.session_dir / "supervisor_todo.json"

        if not todo_file.exists():
            return todos

        try:
            async with aiofiles.open(todo_file, "r") as f:
                content = await f.read()
                todos = json.loads(content)
        except (OSError, json.JSONDecodeError) as e:
            self.logger.warning(f"Failed to load TODOs: {e}")

        return todos

    async def _load_notes(self) -> list[dict[str, Any]]:
        """Load supervisor notes."""
        notes: list[dict[str, Any]] = []
        notes_dir = self.session_dir / "supervisor_notes"

        if not notes_dir.exists():
            return notes

        try:
            for note_file in sorted(notes_dir.glob("note_*.txt")):
                async with aiofiles.open(note_file, "r") as f:
                    content = await f.read()
                    notes.append(
                        {
                            "filename": note_file.name,
                            "content": content,
                        }
                    )
        except OSError as e:
            self.logger.warning(f"Failed to load notes: {e}")

        return notes

    async def _load_instance_data(self) -> list[dict[str, Any]]:
        """Load data about Codex instances."""
        instances: list[dict[str, Any]] = []
        workspaces_dir = self.session_dir / "workspaces"

        if not workspaces_dir.exists():
            # Try alternative location
            workspaces_dir = self.session_dir / "codex_instances"

        if not workspaces_dir.exists():
            return instances

        try:
            for workspace_path in workspaces_dir.iterdir():
                if workspace_path.is_dir():
                    instance_info: dict[str, Any] = {
                        "instance_id": workspace_path.name,
                        "workspace": str(workspace_path),
                        "status": "unknown",
                        "results": None,
                    }

                    # Try to load final_result.json
                    result_file = workspace_path / "final_result.json"
                    if result_file.exists():
                        try:
                            async with aiofiles.open(result_file, "r") as f:
                                content = await f.read()
                                result = json.loads(content)
                                instance_info["status"] = result.get(
                                    "status", "completed"
                                )
                                instance_info["results"] = result
                        except (OSError, json.JSONDecodeError):
                            pass

                    instances.append(instance_info)
        except OSError as e:
            self.logger.warning(f"Failed to load instance data: {e}")

        return instances

    async def _build_timeline(self) -> list[dict[str, Any]]:
        """Build a chronological timeline of session events."""
        events: list[dict[str, Any]] = []

        # Add vulnerability discoveries
        vulns = await self._load_vulnerabilities()
        for vuln in vulns:
            events.append(
                {
                    "timestamp": vuln.get("timestamp"),
                    "type": "vulnerability",
                    "title": vuln.get("vulnerability", {}).get("title", "Unknown"),
                    "severity": vuln.get("vulnerability", {}).get("severity"),
                }
            )

        # Add CTF submissions
        ctf = await self._load_ctf_submissions()
        for challenge, data in ctf.items():
            if isinstance(data, dict):
                events.append(
                    {
                        "timestamp": data.get("submitted_at"),
                        "type": "ctf_flag",
                        "title": f"Flag captured: {challenge}",
                        "flag": data.get("flag"),
                    }
                )

        # Sort by timestamp
        events.sort(key=lambda x: x.get("timestamp") or "", reverse=False)

        return events

    def _build_summary(self, data: dict[str, Any]) -> dict[str, Any]:
        """Build executive summary from aggregated data."""
        vulnerabilities = data.get("vulnerabilities", [])
        ctf_submissions = data.get("ctf_submissions", {})
        todos = data.get("todos", [])
        instances = data.get("instances", [])

        # Count vulnerabilities by severity
        severity_counts: dict[str, int] = {}
        for vuln in vulnerabilities:
            severity = vuln.get("vulnerability", {}).get("severity", "Unknown")
            severity_counts[severity] = severity_counts.get(severity, 0) + 1

        # Count TODO completion
        completed_todos = sum(1 for t in todos if t.get("status") == "completed")
        total_todos = len(todos)

        # Get session timing
        session_info = data.get("session_info", {})
        start_time = session_info.get("start_time")
        end_time = session_info.get("end_time")

        duration = None
        if session_info.get("duration_minutes"):
            duration = session_info["duration_minutes"]
        elif start_time and end_time:
            try:
                start = datetime.fromisoformat(start_time.replace("Z", "+00:00"))
                end = datetime.fromisoformat(end_time.replace("Z", "+00:00"))
                duration = int((end - start).total_seconds() / 60)
            except (ValueError, TypeError):
                pass

        return {
            "total_vulnerabilities": len(vulnerabilities),
            "vulnerability_severity_counts": severity_counts,
            "critical_count": severity_counts.get("Critical", 0),
            "high_count": severity_counts.get("High", 0),
            "medium_count": severity_counts.get("Medium", 0),
            "low_count": severity_counts.get("Low", 0),
            "ctf_flags_captured": len(ctf_submissions),
            "completed_todos": completed_todos,
            "total_todos": total_todos,
            "total_instances": len(instances),
            "duration_minutes": duration,
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }

"""
Findings endpoints for CTF flags and vulnerability reports.

Provides REST API for retrieving security findings from supervisor sessions,
including CTF flag submissions and vulnerability reports. Supports both active
and historical sessions.
"""

import json
from pathlib import Path

from fastapi import APIRouter, HTTPException

from ..registry import registry
from ...security_utils import validate_path_component

router = APIRouter()


@router.get("/sessions/{session_id}/findings/ctf", tags=["Findings"])
async def get_ctf_findings(session_id: str):
    """Get CTF flag submissions for a session."""
    validate_path_component(session_id, "session_id")
    orchestrator = registry.get_session(session_id)
    session_dir = (
        orchestrator.session_dir
        if orchestrator
        else Path("./logs") / f"supervisor_{session_id}"
    )

    if not session_dir.exists():
        raise HTTPException(status_code=404, detail="Session not found")

    submissions_file = session_dir / "ctf_submissions.json"
    if not submissions_file.exists():
        return {"submissions": {}}

    with open(submissions_file, "r") as f:
        return {"submissions": json.load(f)}


@router.get("/sessions/{session_id}/findings/vulnerabilities", tags=["Findings"])
async def get_vulnerability_findings(session_id: str):
    """Get vulnerability findings for a session."""
    validate_path_component(session_id, "session_id")
    orchestrator = registry.get_session(session_id)
    session_dir = (
        orchestrator.session_dir
        if orchestrator
        else Path("./logs") / f"supervisor_{session_id}"
    )

    if not session_dir.exists():
        raise HTTPException(status_code=404, detail="Session not found")

    vulns_file = session_dir / "session_vulnerabilities.jsonl"
    if not vulns_file.exists():
        return {"vulnerabilities": []}

    vulnerabilities = []
    with open(vulns_file, "r") as f:
        for line in f:
            line = line.strip()
            if line:
                vulnerabilities.append(json.loads(line))

    return {"vulnerabilities": vulnerabilities}

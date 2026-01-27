"""
Instance management router for the Panoptes API.

Provides endpoints for managing Codex instances within sessions.
"""

import json
import logging
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from ..registry import registry
from ...security_utils import validate_path_component

logger = logging.getLogger(__name__)

# Security: Maximum number of lines to return for log endpoints (prevents DoS via memory exhaustion)
MAX_TAIL_LINES = 10000

router = APIRouter(prefix="/sessions/{session_id}/instances", tags=["Instances"])


class FollowupRequest(BaseModel):
    message: str


@router.get("")
async def list_instances(session_id: str):
    """List all Codex instances for a session."""
    validate_path_component(session_id, "session_id")

    orchestrator = registry.get_session(session_id)
    if orchestrator:
        return await orchestrator.instance_manager.get_active_instances()

    # For historical/offline sessions, try to read from heartbeat file
    session_dir = Path("./logs") / f"supervisor_{session_id}"
    if not session_dir.exists():
        # Try alternative naming convention
        session_dir = Path("./logs") / f"supervisor_session_{session_id}"

    if session_dir.exists():
        heartbeat_file = session_dir / "supervisor_heartbeat.json"
        if heartbeat_file.exists():
            try:
                with open(heartbeat_file, "r") as f:
                    heartbeat = json.load(f)
                    # Return instances from heartbeat if available
                    instances = heartbeat.get("instances", {})
                    # Ensure each instance has instance_id field
                    for inst_id, inst_data in instances.items():
                        if "instance_id" not in inst_data:
                            inst_data["instance_id"] = inst_id
                        # Map 'task' to 'task_description' for consistency
                        if "task" in inst_data and "task_description" not in inst_data:
                            inst_data["task_description"] = inst_data["task"]
                    return instances
            except (json.JSONDecodeError, KeyError):
                pass
        # Return empty dict if no instance data found
        return {}

    raise HTTPException(status_code=404, detail="Session not found")


@router.post("/{instance_id}/followup")
async def send_followup(session_id: str, instance_id: str, data: FollowupRequest):
    """Send a followup message to a Codex instance."""
    validate_path_component(session_id, "session_id")
    validate_path_component(instance_id, "instance_id")

    orchestrator = registry.get_session(session_id)
    if not orchestrator:
        raise HTTPException(status_code=404, detail="Active session not found")

    success = await orchestrator.instance_manager.send_followup(
        instance_id, data.message
    )
    if not success:
        raise HTTPException(status_code=500, detail="Failed to send followup")
    return {"status": "sent"}


@router.post("/{instance_id}/terminate")
async def terminate_instance(session_id: str, instance_id: str):
    """Terminate a running Codex instance."""
    validate_path_component(session_id, "session_id")
    validate_path_component(instance_id, "instance_id")

    orchestrator = registry.get_session(session_id)
    if not orchestrator:
        raise HTTPException(status_code=404, detail="Active session not found")

    success = await orchestrator.instance_manager.terminate_instance(instance_id)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to terminate instance")
    return {"status": "terminated"}


@router.get("/{instance_id}/logs")
async def get_instance_logs(
    session_id: str,
    instance_id: str,
    tail: int = Query(default=100, ge=1, le=MAX_TAIL_LINES),
):
    """Get logs from a specific Codex instance."""
    validate_path_component(session_id, "session_id")
    validate_path_component(instance_id, "instance_id")

    orchestrator = registry.get_session(session_id)
    if not orchestrator:
        # For historical sessions, we'd need to find the instance log file
        session_dir = Path("./logs") / f"supervisor_{session_id}"
        instance_log = (
            session_dir / "codex_instances" / instance_id / "conversation.log"
        )
        if not instance_log.exists():
            raise HTTPException(status_code=404, detail="Instance log not found")
        with open(instance_log, "r") as f:
            lines = f.readlines()
            return {"logs": "".join(lines[-tail:])}

    logs = await orchestrator.log_reader.read_instance_logs(
        instance_id, tail_lines=tail
    )
    return {"logs": logs}

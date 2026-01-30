"""
Session management endpoints.

Provides REST API for creating, listing, managing, and monitoring
supervisor sessions. Handles session lifecycle, logs, history, and
associated artifacts like SARIF reports and triage status.
"""

import asyncio
import json
import shutil
from pathlib import Path
from typing import Dict, Optional

from fastapi import APIRouter, HTTPException, Query

from ..models import SessionCreate
from ..registry import registry
from ..security import validate_identifier
from ...submissions.sarif import get_sarif_from_session
from fastapi.responses import Response

# Security: Maximum number of lines to return for log endpoints (prevents DoS via memory exhaustion)
MAX_TAIL_LINES = 10000

# Locks for session deletion to prevent race conditions during cleanup
# Uses per-session locks to allow concurrent operations on different sessions
_session_deletion_locks: Dict[str, asyncio.Lock] = {}
_deletion_locks_guard = asyncio.Lock()


async def _get_session_deletion_lock(session_id: str) -> asyncio.Lock:
    """Get or create a lock for a specific session's deletion operation."""
    async with _deletion_locks_guard:
        if session_id not in _session_deletion_locks:
            _session_deletion_locks[session_id] = asyncio.Lock()
        return _session_deletion_locks[session_id]


async def _cleanup_session_deletion_lock(session_id: str) -> None:
    """Remove a session's deletion lock after deletion is complete."""
    async with _deletion_locks_guard:
        _session_deletion_locks.pop(session_id, None)


router = APIRouter()


@router.get("", tags=["Sessions"])
async def list_sessions():
    """List all active and historical sessions."""
    return registry.list_sessions()


@router.post("", tags=["Sessions"])
async def start_session(data: SessionCreate):
    """Start a new supervisor session with the given configuration."""
    import os

    if data.resume_id:
        validate_identifier(data.resume_id, "Resume ID")

    try:
        # Security: Read codex_binary from environment only, not user input
        codex_binary = os.environ.get("CODEX_BINARY", "./codex-rs/target/release/codex")

        session_id = await registry.start_session(
            config=data.config,
            duration=data.duration,
            model=data.model,
            supervisor_provider=data.supervisor_provider,
            subagent_model=data.subagent_model,
            subagent_provider=data.subagent_provider,
            skip_todos=data.skip_todos,
            benchmark_mode=data.benchmark_mode,
            use_prompt_generation=data.use_prompt_generation,
            prescan=data.prescan,
            resume_id=data.resume_id,
            verbose=data.verbose,
            codex_binary=codex_binary,
            finish_on_submit=data.finish_on_submit,
            working_hours_start=data.working_hours_start,
            working_hours_end=data.working_hours_end,
            working_hours_timezone=data.working_hours_timezone,
            openai_key=data.openai_key,
            openrouter_key=data.openrouter_key,
            sec_gemini_key=data.sec_gemini_key,
            litellm_key=data.litellm_key,
        )
        return {"session_id": session_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{session_id}", tags=["Sessions"])
async def get_session_status(session_id: str):
    """Get status of a specific session."""
    validate_identifier(session_id, "Session ID")
    orchestrator = registry.get_session(session_id)
    if not orchestrator:
        # Check if it exists in logs
        session_dir = Path("./logs") / f"supervisor_{session_id}"
        if session_dir.exists():
            heartbeat_file = session_dir / "supervisor_heartbeat.json"
            if heartbeat_file.exists():
                with open(heartbeat_file, "r") as f:
                    return json.load(f)
            return {"status": "off-line", "dir": str(session_dir)}
        raise HTTPException(status_code=404, detail="Session not found")

    # Return active status
    return {
        "session_id": session_id,
        "running": orchestrator.running,
        "iteration": getattr(orchestrator, "iteration", 0),
        "duration": orchestrator.duration_minutes,
        "active_instances": len(orchestrator.instance_manager.instances)
        if hasattr(orchestrator, "instance_manager")
        else 0,
        "working_hours": orchestrator.working_hours.get_status_info()
        if hasattr(orchestrator, "working_hours")
        else None,
    }


@router.delete("/{session_id}", tags=["Sessions"])
async def delete_session(session_id: str):
    """Stop and delete a session and its logs.

    Uses a per-session lock to prevent race conditions between stopping
    the session and deleting its log files.
    """
    validate_identifier(session_id, "Session ID")

    # Acquire a lock for this specific session to prevent concurrent deletion
    # and ensure all writes are flushed before we delete
    lock = await _get_session_deletion_lock(session_id)

    try:
        async with lock:
            # First stop if running - this ensures:
            # 1. The orchestrator is shut down
            # 2. Background tasks are cancelled and awaited
            # 3. Log file handlers are closed and flushed
            await registry.stop_session(session_id)

            # Small delay to ensure file handles are fully released by the OS
            await asyncio.sleep(0.1)

            # Then delete logs
            session_dir = Path("./logs") / f"supervisor_{session_id}"
            if session_dir.exists():
                shutil.rmtree(session_dir)
                return {"status": "deleted", "id": session_id}

            # Try alternative log naming if it exists
            alt_dir = Path("./logs") / f"supervisor_session_{session_id}"
            if alt_dir.exists():
                shutil.rmtree(alt_dir)
                return {"status": "deleted", "id": session_id}

            raise HTTPException(status_code=404, detail="Session directory not found")
    finally:
        # Clean up the lock entry to prevent memory leaks
        await _cleanup_session_deletion_lock(session_id)


@router.get("/{session_id}/logs", tags=["Sessions"])
async def get_session_logs(
    session_id: str,
    tail: int = Query(default=100, ge=1, le=MAX_TAIL_LINES),
    offset: Optional[int] = Query(default=None, ge=0),
):
    """Get supervisor logs for a session.

    If offset is provided, returns logs from that byte position onwards.
    Otherwise, returns the last `tail` lines.
    """
    validate_identifier(session_id, "Session ID")
    orchestrator = registry.get_session(session_id)
    session_dir = (
        orchestrator.session_dir
        if orchestrator
        else Path("./logs") / f"supervisor_{session_id}"
    )

    log_file = session_dir / "supervisor.log"
    if not log_file.exists():
        raise HTTPException(status_code=404, detail="Log file not found")

    # Offset-based reading for incremental updates
    if offset is not None:
        file_size = log_file.stat().st_size
        if offset >= file_size:
            return {"logs": "", "offset": file_size}
        with open(log_file, "r") as f:
            f.seek(offset)
            content = f.read()
            return {"logs": content, "offset": file_size}

    # Tail-based reading (default)
    with open(log_file, "r") as f:
        lines = f.readlines()
        content = "".join(lines[-tail:])
        return {"logs": content, "offset": log_file.stat().st_size}


@router.post("/{session_id}/stop", tags=["Sessions"])
async def stop_session(session_id: str):
    """Stop a running session."""
    validate_identifier(session_id, "Session ID")
    await registry.stop_session(session_id)
    return {"status": "stopping"}


@router.post("/{session_id}/pause", tags=["Sessions"])
async def pause_session(session_id: str):
    """Pause a running session (save state, stop processing)."""
    validate_identifier(session_id, "Session ID")
    orchestrator = registry.get_session(session_id)
    if not orchestrator:
        raise HTTPException(status_code=404, detail="Active session not found")

    # For now, this is a stub that returns success
    # Full implementation would save state and pause processing
    return {"status": "paused", "session_id": session_id}


@router.post("/{session_id}/resume", tags=["Sessions"])
async def resume_session(session_id: str):
    """Resume a paused session."""
    validate_identifier(session_id, "Session ID")
    orchestrator = registry.get_session(session_id)
    if not orchestrator:
        raise HTTPException(status_code=404, detail="Active session not found")

    # For now, this is a stub that returns success
    # Full implementation would restore state and resume processing
    return {"status": "resumed", "session_id": session_id}


@router.get("/{session_id}/history", tags=["Sessions"])
async def get_session_history(
    session_id: str,
    tail: int = Query(default=100, ge=1, le=MAX_TAIL_LINES),
):
    """Get conversation history for a session."""
    validate_identifier(session_id, "Session ID")
    orchestrator = registry.get_session(session_id)
    if orchestrator:
        # Active session: use the tools interface
        result = await orchestrator.tools.handle_tool_call(
            "read_supervisor_conversation", {"tail_lines": tail}
        )
        return {"history": result}

    # Historical session: read from iteration files
    session_dir = Path("./logs") / f"supervisor_{session_id}"
    if not session_dir.exists():
        raise HTTPException(status_code=404, detail="Session not found")

    conversation_files = sorted(session_dir.glob("supervisor_iteration_*.json"))
    if not conversation_files:
        return {"history": "No conversation history found."}

    all_content = []
    for file_path in conversation_files:
        with open(file_path, "r") as f:
            data = json.load(f)

        iteration = data.get("iteration", 0)
        timestamp = data.get("timestamp", "unknown")
        conversation_history = data.get("conversation_history", [])

        all_content.append(f"=== Iteration {iteration} ({timestamp}) ===")

        for msg in conversation_history:
            role = msg.get("role", "unknown")
            content = msg.get("content", "")

            if role == "system":
                all_content.append(
                    f"SYSTEM: {content[:200]}..."
                    if len(content) > 200
                    else f"SYSTEM: {content}"
                )
            elif role == "user":
                all_content.append(f"USER: {content}")
            elif role == "assistant":
                all_content.append(f"ASSISTANT: {content}")

                # Show tool calls if present
                if "tool_calls" in msg:
                    for tool_call in msg["tool_calls"]:
                        func_name = tool_call.get("function", {}).get("name", "")
                        func_args = tool_call.get("function", {}).get("arguments", "")
                        all_content.append(f"  TOOL_CALL: {func_name}({func_args})")
            elif role == "tool":
                tool_id = msg.get("tool_call_id", "unknown")
                all_content.append(f"TOOL_RESULT[{tool_id}]: {content}")

        all_content.append("")  # Empty line between iterations

    # Apply tail limit
    if tail:
        all_content = all_content[-tail:]

    result = "\n".join(all_content)
    return {"history": result if result.strip() else "No conversation content found."}


@router.get("/{session_id}/triage", tags=["Sessions"])
async def get_triage_status(session_id: str):
    """Get triage status for a session."""
    validate_identifier(session_id, "Session ID")
    orchestrator = registry.get_session(session_id)
    if not orchestrator or not orchestrator.triage_manager:
        return {"running_count": 0, "completed_count": 0, "total_triagers": 0}

    return await orchestrator.triage_manager.get_triage_status()


@router.get("/{session_id}/sarif", tags=["Sessions"])
async def get_sarif_output(session_id: str):
    """
    Export session vulnerability findings in SARIF format.

    Returns a SARIF 2.1.0 compliant JSON document containing all
    vulnerability findings from the session. This format is compatible
    with GitHub Security, VS Code, and other security analysis tools.
    """
    validate_identifier(session_id, "Session ID")
    orchestrator = registry.get_session(session_id)
    session_dir = (
        orchestrator.session_dir
        if orchestrator
        else Path("./logs") / f"supervisor_{session_id}"
    )

    # Try alternative log naming pattern
    if not session_dir.exists():
        alt_dir = Path("./logs") / f"supervisor_session_{session_id}"
        if alt_dir.exists():
            session_dir = alt_dir
        else:
            raise HTTPException(status_code=404, detail="Session not found")

    sarif_content = await get_sarif_from_session(session_dir)
    if sarif_content is None:
        raise HTTPException(status_code=500, detail="Failed to generate SARIF output")

    return Response(
        content=sarif_content,
        media_type="application/sarif+json",
        headers={
            "Content-Disposition": f'attachment; filename="{session_id}_findings.sarif"'
        },
    )

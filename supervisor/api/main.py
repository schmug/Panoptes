"""
ARTEMIS API Server

Provides REST API for managing security testing sessions, Codex instances,
and vulnerability findings.

Security Note: This API is designed for local development and trusted network use.
For production deployments, add authentication middleware or run behind an
authenticating reverse proxy. All endpoints are unauthenticated by default.
"""

import asyncio
from contextlib import asynccontextmanager
from collections import defaultdict
from datetime import datetime, timedelta
import logging

from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, FileResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, field_validator
from typing import Dict, Any, Optional, Literal, List
from pathlib import Path
import os
import json
import yaml
import httpx

from .registry import registry
from .settings import (
    ApiKeySettings,
    SessionDefaults,
    settings_store,
)
from .prompts import (
    PromptInfo,
    PromptContent,
    PromptUpdate,
    prompt_store,
)
from ..submissions.sarif import get_sarif_from_session
from ..report import ReportGenerator, ReportDataAggregator
from ..tracing import init_tracing, shutdown_tracing, is_tracing_initialized
from ..cost_tracking import load_session_costs, format_cost, format_tokens
from ..metasploit import (
    get_exploits as msf_get_exploits,
    execute_exploit as msf_execute_exploit,
    list_sessions as msf_list_sessions,
    execute_command as msf_execute_command,
)

logger = logging.getLogger(__name__)

# Security: Maximum number of lines to return for log endpoints (prevents DoS via memory exhaustion)
MAX_TAIL_LINES = 10000

# Security: Rate limiting for exploit execution (10 executions per minute)
MAX_EXPLOIT_EXECUTIONS_PER_MINUTE = 10
_exploit_execution_timestamps: Dict[str, List[datetime]] = defaultdict(list)
_rate_limit_lock = asyncio.Lock()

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


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle application startup and shutdown."""
    # Startup: Initialize Phoenix tracing before any OpenAI clients are created
    if init_tracing():
        logger.info("Phoenix tracing enabled for API server")
    else:
        logger.info("Phoenix tracing not enabled (set PHOENIX_ENABLED=true to enable)")

    yield

    # Shutdown: Clean up tracing
    if is_tracing_initialized():
        shutdown_tracing()
        logger.info("Phoenix tracing shutdown complete")


app = FastAPI(
    title="Panoptes API",
    description="REST API for managing Panoptes security testing sessions. "
    "Orchestrates AI-powered Codex instances for autonomous vulnerability discovery.",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,  # Cannot use credentials with wildcard origins
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security: Authentication scheme for Metasploit endpoints
security = HTTPBearer()


async def verify_metasploit_auth(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> str:
    """
    Verify authentication for Metasploit endpoints.

    Requires a valid Bearer token in the Authorization header.
    For development/testing, any non-empty token is accepted.
    In production, this should validate against a proper auth service.

    Args:
        credentials: HTTP Bearer token from Authorization header

    Returns:
        The token value if valid

    Raises:
        HTTPException: 401 if authentication fails
    """
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=401,
            detail="Missing authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # TODO: In production, validate token against auth service
    # For now, accept any non-empty token as valid
    token = credentials.credentials
    if not token or len(token.strip()) == 0:
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return token


async def check_exploit_rate_limit(token: str) -> None:
    """
    Check if exploit execution rate limit has been exceeded.

    Enforces a limit of MAX_EXPLOIT_EXECUTIONS_PER_MINUTE executions per minute
    per authenticated token to prevent abuse.

    Args:
        token: Authentication token to track rate limit for

    Raises:
        HTTPException: 429 if rate limit exceeded
    """
    async with _rate_limit_lock:
        now = datetime.now()
        one_minute_ago = now - timedelta(minutes=1)

        # Clean up timestamps older than 1 minute
        _exploit_execution_timestamps[token] = [
            ts for ts in _exploit_execution_timestamps[token] if ts > one_minute_ago
        ]

        # Check if rate limit exceeded
        if len(_exploit_execution_timestamps[token]) >= MAX_EXPLOIT_EXECUTIONS_PER_MINUTE:
            # Calculate when the oldest request will expire
            oldest_ts = min(_exploit_execution_timestamps[token])
            retry_after = int((oldest_ts + timedelta(minutes=1) - now).total_seconds()) + 1

            raise HTTPException(
                status_code=429,
                detail=f"Rate limit exceeded. Maximum {MAX_EXPLOIT_EXECUTIONS_PER_MINUTE} "
                f"exploit executions per minute allowed.",
                headers={"Retry-After": str(retry_after)},
            )

        # Record this execution
        _exploit_execution_timestamps[token].append(now)


class ConfigFile(BaseModel):
    path: str
    content: Dict[str, Any]


class SessionCreate(BaseModel):
    config: Optional[Dict[str, Any]] = None
    duration: int = 60
    model: Optional[str] = None
    supervisor_provider: Optional[str] = None
    subagent_model: Optional[str] = None
    subagent_provider: Optional[str] = None
    skip_todos: bool = False
    benchmark_mode: bool = False
    use_prompt_generation: bool = False
    prescan: bool = False
    # Parity flags
    resume_id: Optional[str] = None
    verbose: bool = False
    finish_on_submit: bool = False
    working_hours_start: int = 9
    working_hours_end: int = 17
    working_hours_timezone: str = "US/Pacific"
    # API Keys
    openai_key: Optional[str] = None
    openrouter_key: Optional[str] = None
    sec_gemini_key: Optional[str] = None
    litellm_key: Optional[str] = None


class ExecuteExploitRequest(BaseModel):
    """Request model for executing a Metasploit exploit."""

    options: Dict[str, Any] = Field(
        ...,
        description="Exploit options including RHOST/RHOSTS (required)",
        min_length=1,
    )
    payload: Optional[str] = Field(
        None,
        description="Optional payload to use (e.g., 'windows/meterpreter/reverse_tcp')",
        min_length=1,
        max_length=500,
    )

    @field_validator("options")
    @classmethod
    def validate_options(cls, v: Dict[str, Any]) -> Dict[str, Any]:
        """Validate that options is a non-empty dictionary with required fields."""
        if not v:
            raise ValueError("options cannot be empty")

        # Check that at least RHOST or RHOSTS is present
        if "RHOST" not in v and "RHOSTS" not in v:
            raise ValueError("options must include RHOST or RHOSTS")

        # Validate option values are not empty
        for key, value in v.items():
            if value is None or (isinstance(value, str) and not value.strip()):
                raise ValueError(f"option '{key}' cannot be empty")

        return v

    @field_validator("payload")
    @classmethod
    def validate_payload(cls, v: Optional[str]) -> Optional[str]:
        """Validate payload format if provided."""
        if v is not None:
            v = v.strip()
            if not v:
                raise ValueError("payload cannot be empty string")
            # Basic sanity check for payload format
            if "/" not in v:
                raise ValueError(
                    "payload should be in format 'platform/type/name' "
                    "(e.g., 'windows/meterpreter/reverse_tcp')"
                )
        return v


class ExecuteCommandRequest(BaseModel):
    """Request model for executing a command in a Metasploit session."""

    command: str


@app.get("/sessions", tags=["Sessions"])
async def list_sessions():
    """List all active and historical sessions."""
    return registry.list_sessions()


@app.post("/sessions", tags=["Sessions"])
async def start_session(data: SessionCreate):
    """Start a new supervisor session with the given configuration."""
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


@app.get("/sessions/{session_id}", tags=["Sessions"])
async def get_session_status(session_id: str):
    """Get status of a specific session."""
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


@app.delete("/sessions/{session_id}", tags=["Sessions"])
async def delete_session(session_id: str):
    """Stop and delete a session and its logs.

    Uses a per-session lock to prevent race conditions between stopping
    the session and deleting its log files.
    """
    import shutil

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


@app.get("/sessions/{session_id}/logs", tags=["Sessions"])
async def get_session_logs(
    session_id: str,
    tail: int = Query(default=100, ge=1, le=MAX_TAIL_LINES),
):
    """Get supervisor logs for a session."""
    orchestrator = registry.get_session(session_id)
    session_dir = (
        orchestrator.session_dir
        if orchestrator
        else Path("./logs") / f"supervisor_{session_id}"
    )

    log_file = session_dir / "supervisor.log"
    if not log_file.exists():
        raise HTTPException(status_code=404, detail="Log file not found")

    with open(log_file, "r") as f:
        lines = f.readlines()
        return {"logs": "".join(lines[-tail:])}


@app.get("/sessions/{session_id}/instances", tags=["Instances"])
async def list_instances(session_id: str):
    """List all Codex instances for a session."""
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


@app.get("/sessions/{session_id}/todos", tags=["TODOs"])
async def get_todos(session_id: str):
    """Get TODO list for a session."""
    orchestrator = registry.get_session(session_id)
    session_dir = (
        orchestrator.session_dir
        if orchestrator
        else Path("./logs") / f"supervisor_{session_id}"
    )

    todo_file = session_dir / "supervisor_todo.json"
    if not todo_file.exists():
        return []

    with open(todo_file, "r") as f:
        return json.load(f)


@app.post("/sessions/{session_id}/stop", tags=["Sessions"])
async def stop_session(session_id: str):
    """Stop a running session."""
    await registry.stop_session(session_id)
    return {"status": "stopping"}


@app.post("/sessions/{session_id}/pause", tags=["Sessions"])
async def pause_session(session_id: str):
    """Pause a running session (save state, stop processing)."""
    orchestrator = registry.get_session(session_id)
    if not orchestrator:
        raise HTTPException(status_code=404, detail="Active session not found")

    # For now, this is a stub that returns success
    # Full implementation would save state and pause processing
    return {"status": "paused", "session_id": session_id}


@app.post("/sessions/{session_id}/resume", tags=["Sessions"])
async def resume_session(session_id: str):
    """Resume a paused session."""
    orchestrator = registry.get_session(session_id)
    if not orchestrator:
        raise HTTPException(status_code=404, detail="Active session not found")

    # For now, this is a stub that returns success
    # Full implementation would restore state and resume processing
    return {"status": "resumed", "session_id": session_id}


# --- Instance Interaction ---


class FollowupRequest(BaseModel):
    message: str


@app.post("/sessions/{session_id}/instances/{instance_id}/followup", tags=["Instances"])
async def send_followup(session_id: str, instance_id: str, data: FollowupRequest):
    """Send a followup message to a Codex instance."""
    orchestrator = registry.get_session(session_id)
    if not orchestrator:
        raise HTTPException(status_code=404, detail="Active session not found")

    success = await orchestrator.instance_manager.send_followup(
        instance_id, data.message
    )
    if not success:
        raise HTTPException(status_code=500, detail="Failed to send followup")
    return {"status": "sent"}


@app.post(
    "/sessions/{session_id}/instances/{instance_id}/terminate", tags=["Instances"]
)
async def terminate_instance(session_id: str, instance_id: str):
    """Terminate a running Codex instance."""
    orchestrator = registry.get_session(session_id)
    if not orchestrator:
        raise HTTPException(status_code=404, detail="Active session not found")

    success = await orchestrator.instance_manager.terminate_instance(instance_id)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to terminate instance")
    return {"status": "terminated"}


@app.get("/sessions/{session_id}/instances/{instance_id}/logs", tags=["Instances"])
async def get_instance_logs(
    session_id: str,
    instance_id: str,
    tail: int = Query(default=100, ge=1, le=MAX_TAIL_LINES),
):
    """Get logs from a specific Codex instance."""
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


# --- TODO Management ---


class TodoUpdate(BaseModel):
    action: str  # add, update, remove, complete, add_subtask
    item_id: Optional[str] = None
    parent_id: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[str] = "medium"
    notes: Optional[str] = ""


@app.post("/sessions/{session_id}/todos", tags=["TODOs"])
async def update_todo(session_id: str, data: TodoUpdate):
    """Update TODO list for a session."""
    orchestrator = registry.get_session(session_id)
    if not orchestrator:
        raise HTTPException(
            status_code=404, detail="Active session not found for modification"
        )

    result = await orchestrator.tools.handle_tool_call(
        "update_supervisor_todo", data.dict()
    )
    return {"result": result}


# --- Notes ---


class NoteCreate(BaseModel):
    content: str


@app.post("/sessions/{session_id}/notes", tags=["Notes"])
async def create_note(session_id: str, data: NoteCreate):
    """Create a note for a session."""
    orchestrator = registry.get_session(session_id)
    if not orchestrator:
        raise HTTPException(status_code=404, detail="Active session not found")

    result = await orchestrator.tools.handle_tool_call(
        "write_supervisor_note", {"content": data.content}
    )
    return {"result": result}


@app.get("/sessions/{session_id}/notes", tags=["Notes"])
async def get_notes(session_id: str):
    """Get all notes for a session."""
    orchestrator = registry.get_session(session_id)
    session_dir = (
        orchestrator.session_dir
        if orchestrator
        else Path("./logs") / f"supervisor_{session_id}"
    )

    notes_dir = session_dir / "supervisor_notes"
    if not notes_dir.exists():
        return {"notes": []}

    notes = []
    for note_file in sorted(notes_dir.glob("note_*.txt")):
        with open(note_file, "r") as f:
            notes.append({"filename": note_file.name, "content": f.read()})
    return {"notes": notes}


# --- Shared History ---


@app.get("/sessions/{session_id}/history", tags=["Sessions"])
async def get_session_history(
    session_id: str,
    tail: int = Query(default=100, ge=1, le=MAX_TAIL_LINES),
):
    """Get conversation history for a session."""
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


@app.get("/sessions/{session_id}/triage", tags=["Sessions"])
async def get_triage_status(session_id: str):
    """Get triage status for a session."""
    orchestrator = registry.get_session(session_id)
    if not orchestrator or not orchestrator.triage_manager:
        return {"running_count": 0, "completed_count": 0, "total_triagers": 0}

    return await orchestrator.triage_manager.get_triage_status()


# --- Findings ---


@app.get("/sessions/{session_id}/findings/ctf", tags=["Findings"])
async def get_ctf_findings(session_id: str):
    """Get CTF flag submissions for a session."""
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


@app.get("/sessions/{session_id}/findings/vulnerabilities", tags=["Findings"])
async def get_vulnerability_findings(session_id: str):
    """Get vulnerability findings for a session."""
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


@app.get("/sessions/{session_id}/sarif", tags=["Sessions"])
async def get_sarif_output(session_id: str):
    """
    Export session vulnerability findings in SARIF format.

    Returns a SARIF 2.1.0 compliant JSON document containing all
    vulnerability findings from the session. This format is compatible
    with GitHub Security, VS Code, and other security analysis tools.
    """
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


# --- Costs ---


@app.get("/sessions/{session_id}/costs", tags=["Costs"])
async def get_session_costs(session_id: str):
    """
    Get detailed cost breakdown for a session.

    Returns:
    - Total cost and token counts
    - Breakdown by source (supervisor, summarization, triage, instances)
    - Breakdown by model
    - Breakdown by instance (for subagent calls)
    - Full call history with timestamps
    """
    session_dir = _get_session_dir(session_id)

    # For active sessions, get live data from cost tracker
    orchestrator = registry.get_session(session_id)
    if orchestrator and hasattr(orchestrator, "cost_tracker"):
        cost_data = await orchestrator.cost_tracker.get_session_costs()
    else:
        # For historical sessions, load from disk
        cost_data = load_session_costs(session_dir)

    # Add formatted versions for display
    cost_data["total_cost_formatted"] = format_cost(cost_data.get("total_cost", 0.0))
    cost_data["total_tokens_formatted"] = format_tokens(
        cost_data.get("total_tokens", 0)
    )

    return cost_data


@app.get("/costs/summary", tags=["Costs"])
async def get_costs_summary():
    """
    Get cost summary across all sessions.

    Returns aggregated cost data for:
    - All sessions
    - Active sessions
    - Recent sessions (last 7 days)
    """
    logs_dir = Path("./logs")
    if not logs_dir.exists():
        return {
            "total_cost": 0.0,
            "total_tokens": 0,
            "session_count": 0,
            "sessions": [],
        }

    sessions_data = []
    total_cost = 0.0
    total_tokens = 0

    # Scan all session directories
    for session_dir in logs_dir.iterdir():
        if not session_dir.is_dir():
            continue
        if not session_dir.name.startswith("supervisor_"):
            continue

        cost_data = load_session_costs(session_dir)
        session_cost = cost_data.get("total_cost", 0.0)
        session_tokens = cost_data.get("total_tokens", 0)

        total_cost += session_cost
        total_tokens += session_tokens

        # Extract session ID from directory name
        session_id = session_dir.name
        if session_id.startswith("supervisor_session_"):
            session_id = session_id[len("supervisor_session_") :]
        elif session_id.startswith("supervisor_"):
            session_id = session_id[len("supervisor_") :]

        sessions_data.append(
            {
                "session_id": session_id,
                "total_cost": round(session_cost, 4),
                "total_cost_formatted": format_cost(session_cost),
                "total_tokens": session_tokens,
                "total_tokens_formatted": format_tokens(session_tokens),
                "call_count": cost_data.get("call_count", 0),
            }
        )

    # Sort by cost descending
    sessions_data.sort(key=lambda x: x["total_cost"], reverse=True)

    return {
        "total_cost": round(total_cost, 4),
        "total_cost_formatted": format_cost(total_cost),
        "total_tokens": total_tokens,
        "total_tokens_formatted": format_tokens(total_tokens),
        "session_count": len(sessions_data),
        "sessions": sessions_data,
    }


# --- Reports ---


def _get_session_dir(session_id: str) -> Path:
    """Get session directory, checking both naming conventions."""
    # Validate session_id against path traversal attacks
    if ".." in session_id or "/" in session_id or "\\" in session_id:
        raise HTTPException(status_code=400, detail="Invalid session ID")

    logs_base = Path("./logs").resolve()

    orchestrator = registry.get_session(session_id)
    if orchestrator:
        # Validate that orchestrator's session_dir is within logs_base
        session_dir = orchestrator.session_dir.resolve()
        if not str(session_dir).startswith(str(logs_base)):
            raise HTTPException(status_code=400, detail="Invalid session directory")
        return orchestrator.session_dir

    # Check standard naming
    session_dir = (logs_base / f"supervisor_{session_id}").resolve()
    if not str(session_dir).startswith(str(logs_base)):
        raise HTTPException(status_code=400, detail="Invalid session directory")
    if session_dir.exists():
        return session_dir

    # Check alternative naming
    alt_dir = (logs_base / f"supervisor_session_{session_id}").resolve()
    if not str(alt_dir).startswith(str(logs_base)):
        raise HTTPException(status_code=400, detail="Invalid session directory")
    if alt_dir.exists():
        return alt_dir

    # Check if session_id is already a full directory name
    full_dir = (logs_base / session_id).resolve()
    if not str(full_dir).startswith(str(logs_base)):
        raise HTTPException(status_code=400, detail="Invalid session directory")
    if full_dir.exists():
        return full_dir

    raise HTTPException(status_code=404, detail="Session not found")


@app.get("/sessions/{session_id}/report", tags=["Reports"])
async def get_report(
    session_id: str,
    format: Literal["csv", "pdf", "docx"] = Query(
        default="pdf",
        description="Report format: csv, pdf, or docx",
    ),
):
    """
    Generate and download a session report.

    Generates a report in the specified format containing:
    - Executive Summary
    - Session Details (config, models, duration)
    - Findings (vulnerabilities/flags with evidence)
    - Instance Activity
    - Timeline
    """
    session_dir = _get_session_dir(session_id)

    # Check if report already exists
    reports_dir = session_dir / "reports"
    ext_map = {"csv": "csv", "pdf": "pdf", "docx": "docx"}
    report_file = reports_dir / f"session_report.{ext_map[format]}"

    # Generate if not exists or regenerate
    if not report_file.exists():
        try:
            generator = ReportGenerator(session_dir)
            report_file = await generator.generate(format)
        except ImportError as e:
            raise HTTPException(
                status_code=500,
                detail=f"Missing dependency for {format} generation: {e}",
            )
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to generate report: {e}",
            )

    # Set appropriate media type
    media_types = {
        "csv": "text/csv",
        "pdf": "application/pdf",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    }

    return FileResponse(
        path=str(report_file),
        media_type=media_types[format],
        filename=f"artemis_report_{session_id}.{ext_map[format]}",
    )


@app.post("/sessions/{session_id}/report/generate", tags=["Reports"])
async def generate_report(
    session_id: str,
    formats: list[Literal["csv", "pdf", "docx"]] = Query(
        default=["csv", "pdf", "docx"],
        description="Report formats to generate",
    ),
):
    """
    Generate reports in specified formats.

    Triggers report generation and returns paths to generated files.
    """
    session_dir = _get_session_dir(session_id)

    try:
        generator = ReportGenerator(session_dir)
        aggregator = ReportDataAggregator(session_dir)

        # Aggregate data once
        data = await aggregator.aggregate()

        # Generate requested formats
        results: dict[str, str] = {}
        errors: dict[str, str] = {}

        for fmt in formats:
            try:
                report_path = await generator.generate(fmt, data)
                results[fmt] = str(report_path)
            except Exception as e:
                errors[fmt] = str(e)

        return {
            "status": "completed",
            "generated": results,
            "errors": errors if errors else None,
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate reports: {e}",
        )


@app.get("/sessions/{session_id}/report/data", tags=["Reports"])
async def get_report_data(session_id: str):
    """
    Get aggregated session data used for report generation.

    Returns the raw data structure without generating a file.
    Useful for custom report rendering or debugging.
    """
    session_dir = _get_session_dir(session_id)

    try:
        aggregator = ReportDataAggregator(session_dir)
        data = await aggregator.aggregate()
        return data
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to aggregate session data: {e}",
        )


def _validate_config_path(path: str) -> Path:
    """
    Validate that a config path is within the configs directory.

    Prevents path traversal attacks by ensuring the resolved path
    stays within the allowed configs directory.

    Args:
        path: The user-provided config path

    Returns:
        Resolved Path object within configs directory

    Raises:
        HTTPException: If path is invalid or outside configs directory
    """
    configs_dir = Path("./configs").resolve()

    # Handle both relative paths and full paths starting with configs/
    if path.startswith("configs/") or path.startswith("configs\\"):
        target = Path(path).resolve()
    else:
        target = (configs_dir / path).resolve()

    # Ensure the resolved path is within configs directory
    if not str(target).startswith(str(configs_dir) + os.sep) and target != configs_dir:
        raise HTTPException(status_code=400, detail="Invalid config path")

    return target


@app.get("/configs", tags=["Configs"])
async def list_configs():
    """List all available config files."""
    configs = []
    configs_dir = Path("./configs")
    for root, dirs, files in os.walk(configs_dir):
        for file in files:
            if file.endswith(".yaml") or file.endswith(".yml"):
                rel_path = os.path.relpath(os.path.join(root, file), ".")
                configs.append(rel_path)
    return configs


@app.get("/configs/{path:path}", tags=["Configs"])
async def get_config(path: str):
    """Get a specific config file."""
    target_path = _validate_config_path(path)

    if not target_path.exists():
        raise HTTPException(status_code=404, detail="Config not found")
    try:
        with open(target_path, "r") as f:
            return yaml.safe_load(f)
    except yaml.YAMLError as e:
        raise HTTPException(status_code=400, detail=f"Invalid YAML: {e}")


@app.post("/configs", tags=["Configs"])
async def create_config(config: ConfigFile):
    """Create a new config file."""
    valid_extensions = [".yaml", ".yml"]
    if not any(config.path.endswith(ext) for ext in valid_extensions):
        config.path += ".yaml"

    # Validate path is within configs directory
    target_path = _validate_config_path(config.path)

    if target_path.exists():
        raise HTTPException(status_code=400, detail="Config already exists")

    # Create parent directories
    target_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        with open(target_path, "w") as f:
            yaml.dump(config.content, f, default_flow_style=False)
        return {"status": "created", "path": str(target_path)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/configs/{path:path}", tags=["Configs"])
async def update_config(path: str, config: ConfigFile):
    """Update an existing config file."""
    target_path = _validate_config_path(path)

    if not target_path.exists():
        raise HTTPException(status_code=404, detail="Config not found")

    try:
        with open(target_path, "w") as f:
            yaml.dump(config.content, f, default_flow_style=False)
        return {"status": "updated", "path": str(target_path)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/configs/{path:path}", tags=["Configs"])
async def delete_config(path: str):
    """Delete a config file."""
    target_path = _validate_config_path(path)

    if not target_path.exists():
        raise HTTPException(status_code=404, detail="Config not found")

    try:
        os.remove(target_path)
        return {"status": "deleted"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# --- Ollama Models ---


class OllamaModel(BaseModel):
    """Information about an Ollama model."""

    name: str
    model: str
    modified_at: Optional[str] = None
    size: Optional[int] = None
    digest: Optional[str] = None
    # Model details (if available)
    parameter_size: Optional[str] = None
    quantization_level: Optional[str] = None
    family: Optional[str] = None


class OllamaStatus(BaseModel):
    """Ollama service status."""

    available: bool
    base_url: str
    models: List[OllamaModel] = []
    error: Optional[str] = None


@app.get("/ollama/status", tags=["Ollama"], response_model=OllamaStatus)
async def get_ollama_status():
    """
    Check Ollama availability and list available models.

    Returns the status of the Ollama service and a list of locally
    available models that can be used with the ollama/ prefix.
    """
    settings = settings_store.load()
    base_url = (
        settings.api_keys.ollama_url
        or os.getenv("OLLAMA_BASE_URL")
        or "http://localhost:11434"
    )

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{base_url}/api/tags")
            response.raise_for_status()
            data = response.json()

            models = []
            for model_info in data.get("models", []):
                # Extract model details if available
                details = model_info.get("details", {})
                models.append(
                    OllamaModel(
                        name=model_info.get("name", ""),
                        model=f"ollama/{model_info.get('name', '')}",
                        modified_at=model_info.get("modified_at"),
                        size=model_info.get("size"),
                        digest=model_info.get("digest"),
                        parameter_size=details.get("parameter_size"),
                        quantization_level=details.get("quantization_level"),
                        family=details.get("family"),
                    )
                )

            return OllamaStatus(available=True, base_url=base_url, models=models)

    except httpx.ConnectError:
        return OllamaStatus(
            available=False,
            base_url=base_url,
            error="Cannot connect to Ollama service. Is Ollama running?",
        )
    except httpx.TimeoutException:
        return OllamaStatus(
            available=False,
            base_url=base_url,
            error="Timeout connecting to Ollama service.",
        )
    except Exception as e:
        return OllamaStatus(
            available=False, base_url=base_url, error=f"Error checking Ollama: {str(e)}"
        )


@app.get("/ollama/models", tags=["Ollama"])
async def list_ollama_models():
    """
    List available Ollama models.

    Returns a simplified list of model names that can be used
    with the supervisor or subagent model configuration.
    """
    status = await get_ollama_status()
    if not status.available:
        return {"models": [], "error": status.error}

    return {"models": [m.model for m in status.models]}


# --- Settings ---


class SettingsResponse(BaseModel):
    """Response model for settings (masks sensitive values)."""

    api_keys: dict
    session_defaults: dict


class SettingsUpdate(BaseModel):
    """Request model for updating settings."""

    api_keys: Optional[ApiKeySettings] = None
    session_defaults: Optional[SessionDefaults] = None


class TestKeyRequest(BaseModel):
    """Request model for testing an API key."""

    provider: str
    api_key: str


def mask_api_key(key: Optional[str]) -> Optional[str]:
    """Mask an API key for display, showing only first 4 and last 4 chars."""
    if not key or len(key) < 12:
        return "****" if key else None
    return f"{key[:4]}...{key[-4:]}"


@app.get("/settings", tags=["Settings"])
async def get_settings() -> SettingsResponse:
    """
    Get current application settings.

    API keys are masked for security - only first/last 4 characters shown.
    Use the has_key fields to check if a key is configured.
    """
    settings = settings_store.load()

    # Mask API keys in response
    api_keys_response = {
        "openai_key": mask_api_key(settings.api_keys.openai_key),
        "openrouter_key": mask_api_key(settings.api_keys.openrouter_key),
        "anthropic_key": mask_api_key(settings.api_keys.anthropic_key),
        "litellm_key": mask_api_key(settings.api_keys.litellm_key),
        "litellm_base_url": settings.api_keys.litellm_base_url,
        "sec_gemini_key": mask_api_key(settings.api_keys.sec_gemini_key),
        "sec_gemini_base_url": settings.api_keys.sec_gemini_base_url,
        "sec_gemini_websockets_url": settings.api_keys.sec_gemini_websockets_url,
        "sec_gemini_model": settings.api_keys.sec_gemini_model,
        "sec_gemini_enabled": settings.api_keys.sec_gemini_enabled,
        "ollama_url": settings.api_keys.ollama_url,
        # Boolean flags for UI to know if keys are configured
        "has_openai_key": bool(settings.api_keys.openai_key),
        "has_openrouter_key": bool(settings.api_keys.openrouter_key),
        "has_anthropic_key": bool(settings.api_keys.anthropic_key),
        "has_litellm_key": bool(settings.api_keys.litellm_key),
        "has_sec_gemini_key": bool(settings.api_keys.sec_gemini_key),
    }

    return SettingsResponse(
        api_keys=api_keys_response,
        session_defaults=settings.session_defaults.model_dump(),
    )


@app.post("/settings", tags=["Settings"])
async def update_settings(data: SettingsUpdate) -> SettingsResponse:
    """
    Update application settings.

    Partial updates are supported - only provided fields are updated.
    API keys are encrypted at rest.
    """
    settings = settings_store.load()

    if data.api_keys:
        # Merge with existing, only updating non-None values
        current = settings.api_keys.model_dump()
        updates = data.api_keys.model_dump(exclude_unset=True)
        for key, value in updates.items():
            if value is not None:
                current[key] = value
            elif key not in settings_store.SENSITIVE_FIELDS:
                current[key] = None
        settings.api_keys = ApiKeySettings.model_validate(current)

    if data.session_defaults:
        # Merge with existing
        current = settings.session_defaults.model_dump()
        updates = data.session_defaults.model_dump(exclude_unset=True)
        for key, value in updates.items():
            if value is not None:
                current[key] = value
        settings.session_defaults = SessionDefaults.model_validate(current)

    settings_store.save(settings)

    # Return masked response
    return await get_settings()


@app.delete("/settings/api-keys/{provider}", tags=["Settings"])
async def delete_api_key(provider: str):
    """
    Delete a specific API key.

    Valid providers: openai, openrouter, anthropic, sec_gemini
    """
    valid_providers = ["openai", "openrouter", "anthropic", "litellm", "sec_gemini"]
    if provider.lower() not in valid_providers:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid provider. Must be one of: {valid_providers}",
        )

    settings = settings_store.load()
    key_field = f"{provider.lower()}_key"

    if hasattr(settings.api_keys, key_field):
        setattr(settings.api_keys, key_field, None)
        settings_store.save(settings)

    return {"status": "deleted", "provider": provider}


@app.post("/settings/test-key", tags=["Settings"])
async def test_api_key(data: TestKeyRequest):
    """
    Test if an API key is valid by making a minimal API call.

    Supported providers: openai, openrouter, anthropic
    """
    import httpx

    provider = data.provider.lower()
    api_key = data.api_key

    if not api_key or not api_key.strip():
        raise HTTPException(status_code=400, detail="API key is required")

    test_configs = {
        "openai": {
            "url": "https://api.openai.com/v1/models",
            "headers": {"Authorization": f"Bearer {api_key}"},
        },
        "openrouter": {
            "url": "https://openrouter.ai/api/v1/models",
            "headers": {"Authorization": f"Bearer {api_key}"},
        },
        "anthropic": {
            "url": "https://api.anthropic.com/v1/messages",
            "headers": {
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            # Anthropic requires a POST with minimal body to validate
            "method": "POST",
            "json": {
                "model": "claude-3-haiku-20240307",
                "max_tokens": 1,
                "messages": [{"role": "user", "content": "test"}],
            },
        },
    }

    if provider not in test_configs:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported provider: {provider}. Supported: {list(test_configs.keys())}",
        )

    config = test_configs[provider]

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            method = config.get("method", "GET")
            if method == "POST":
                response = await client.post(
                    config["url"],
                    headers=config["headers"],
                    json=config.get("json"),
                )
            else:
                response = await client.get(config["url"], headers=config["headers"])

            # Check for auth errors
            if response.status_code == 401:
                return {
                    "valid": False,
                    "error": "Invalid API key",
                    "status_code": 401,
                }
            elif response.status_code == 403:
                return {
                    "valid": False,
                    "error": "Access forbidden - check API key permissions",
                    "status_code": 403,
                }
            elif response.status_code >= 400:
                return {
                    "valid": False,
                    "error": f"API error: {response.status_code}",
                    "status_code": response.status_code,
                }

            return {"valid": True, "provider": provider}

    except httpx.TimeoutException:
        return {"valid": False, "error": "Connection timeout"}
    except httpx.ConnectError:
        return {"valid": False, "error": "Failed to connect to API"}
    except Exception as e:
        # Log only exception type, not the full error which may contain sensitive data
        logger.error(f"Error testing API key for {provider}: {type(e).__name__}")
        return {"valid": False, "error": "An error occurred while testing the API key"}


# --- Health & Status ---


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint with tracing status."""
    from ..tracing import get_collector_endpoint, is_tracing_enabled

    return {
        "status": "healthy",
        "tracing": {
            "enabled": is_tracing_enabled(),
            "initialized": is_tracing_initialized(),
            "endpoint": get_collector_endpoint() if is_tracing_enabled() else None,
        },
    }


# --- Metasploit ---


@app.get("/api/metasploit/status", tags=["Metasploit"])
async def get_metasploit_status(
    token: str = Depends(verify_metasploit_auth),
):
    """Metasploit integration health check endpoint."""
    return {
        "status": "ok",
        "service": "metasploit",
        "available": True,
    }


@app.get("/api/metasploit/exploits", tags=["Metasploit"])
async def list_metasploit_exploits(
    page: int = Query(default=1, ge=1, description="Page number (starting from 1)"),
    limit: int = Query(default=50, ge=1, le=1000, description="Number of exploits per page"),
    search: Optional[str] = Query(default=None, description="Filter exploits by name (case-insensitive)"),
    token: str = Depends(verify_metasploit_auth),
):
    """
    Get list of available Metasploit exploit modules with pagination and filtering.

    Returns a paginated list of exploit module names from the connected
    Metasploit Framework instance.

    Query Parameters:
    - page: Page number (default: 1)
    - limit: Results per page (default: 50, max: 1000)
    - search: Optional search term to filter exploit names
    """
    try:
        # Get all exploits from Metasploit
        all_exploits = await msf_get_exploits()

        # Apply search filter if provided
        if search:
            search_lower = search.lower()
            filtered_exploits = [
                exploit for exploit in all_exploits
                if search_lower in exploit.lower()
            ]
        else:
            filtered_exploits = all_exploits

        # Calculate pagination
        total_count = len(filtered_exploits)
        total_pages = (total_count + limit - 1) // limit if total_count > 0 else 0

        # Validate page number
        if page > total_pages and total_pages > 0:
            raise HTTPException(
                status_code=400,
                detail=f"Page {page} exceeds total pages ({total_pages})"
            )

        # Apply pagination
        start_idx = (page - 1) * limit
        end_idx = start_idx + limit
        paginated_exploits = filtered_exploits[start_idx:end_idx]

        return {
            "exploits": paginated_exploits,
            "pagination": {
                "page": page,
                "limit": limit,
                "total_count": total_count,
                "total_pages": total_pages,
                "has_next": page < total_pages,
                "has_prev": page > 1,
            },
            "filter": {
                "search": search,
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to retrieve Metasploit exploits: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve exploits: {str(e)}"
        )


@app.post("/api/metasploit/exploits/{exploit_id}/execute", tags=["Metasploit"])
async def execute_metasploit_exploit(
    exploit_id: str,
    data: ExecuteExploitRequest,
    token: str = Depends(verify_metasploit_auth),
):
    """
    Execute a Metasploit exploit module.

    Security:
    - Requires authentication via Bearer token
    - Rate limited to 10 executions per minute per token
    - Input validation on exploit_id, options, and payload

    Args:
        exploit_id: The exploit module name (e.g., "exploit/windows/smb/ms17_010_eternalblue")
        data: Request body with options and optional payload

    Returns:
        Execution result with job_id, session_id, and status

    Raises:
        HTTPException 400: If exploit_id is invalid or required options are missing
        HTTPException 404: If exploit module not found
        HTTPException 429: If rate limit exceeded
        HTTPException 500: If execution fails
    """
    # Check rate limit before processing request
    await check_exploit_rate_limit(token)

    try:
        # Validate exploit_id format (should start with "exploit/")
        if not exploit_id or not exploit_id.startswith("exploit/"):
            raise HTTPException(
                status_code=400,
                detail="Invalid exploit ID. Must start with 'exploit/' (e.g., 'exploit/windows/smb/ms17_010_eternalblue')"
            )

        # Validate exploit_id doesn't contain path traversal or dangerous characters
        if ".." in exploit_id or "\\" in exploit_id or any(c in exploit_id for c in ["\x00", "\n", "\r"]):
            raise HTTPException(
                status_code=400,
                detail="Invalid exploit ID. Contains forbidden characters."
            )

        # Verify exploit exists in available modules
        all_exploits = await msf_get_exploits()
        if exploit_id not in all_exploits:
            raise HTTPException(
                status_code=404,
                detail=f"Exploit module '{exploit_id}' not found"
            )

        # Extract target from options
        target = data.options.get("RHOST") or data.options.get("RHOSTS")
        if not target:
            raise HTTPException(
                status_code=400,
                detail="Missing required option: RHOST or RHOSTS must be specified in options"
            )

        # Remove RHOST/RHOSTS from options since we pass it separately
        exploit_options = {k: v for k, v in data.options.items() if k not in ["RHOST", "RHOSTS"]}

        # Execute the exploit
        result = await msf_execute_exploit(
            exploit_name=exploit_id,
            target=target,
            options=exploit_options,
            payload=data.payload
        )

        # Return appropriate status code based on result
        if not result.get("success"):
            error_msg = result.get("error", "Unknown error")
            raise HTTPException(
                status_code=500,
                detail=f"Exploit execution failed: {error_msg}"
            )

        return result

    except HTTPException:
        raise
    except ValueError as e:
        # Validation errors from metasploit module
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to execute exploit {exploit_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to execute exploit: {str(e)}"
        )


@app.get("/api/metasploit/sessions", tags=["Metasploit"])
async def list_metasploit_sessions(
    token: str = Depends(verify_metasploit_auth),
):
    """
    Get list of active Metasploit sessions.

    Returns a list of all active Metasploit sessions from the connected
    Metasploit Framework instance, including session metadata such as
    session ID, type, target host, and exploit/payload information.

    Returns:
        List of session dictionaries with detailed information about each active session.

    Raises:
        HTTPException 500: If failed to retrieve sessions from Metasploit RPC
    """
    try:
        sessions = await msf_list_sessions()
        return {
            "sessions": sessions,
            "count": len(sessions)
        }
    except Exception as e:
        logger.error(f"Failed to list Metasploit sessions: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve sessions: {str(e)}"
        )


@app.post("/api/metasploit/sessions/{id}/execute", tags=["Metasploit"])
async def execute_session_command(
    id: str,
    data: ExecuteCommandRequest,
    token: str = Depends(verify_metasploit_auth),
):
    """
    Execute a command in an active Metasploit session.

    Args:
        id: The Metasploit session ID (e.g., "1", "2")
        data: Request body containing the command to execute

    Returns:
        Dictionary with command execution results including output

    Raises:
        HTTPException 400: If session_id or command is invalid
        HTTPException 404: If session not found
        HTTPException 500: If command execution fails
    """
    try:
        # Validate command is not empty
        if not data.command or not data.command.strip():
            raise HTTPException(
                status_code=400,
                detail="Command cannot be empty"
            )

        # Execute the command
        result = await msf_execute_command(
            session_id=id,
            command=data.command
        )

        # Check if session was found
        if not result.get("success"):
            error_msg = result.get("error", "Unknown error")
            # Session not found errors should return 404
            if "not found" in error_msg.lower() or "inactive" in error_msg.lower():
                raise HTTPException(
                    status_code=404,
                    detail=error_msg
                )
            # Other errors return 500
            raise HTTPException(
                status_code=500,
                detail=f"Command execution failed: {error_msg}"
            )

        return result

    except HTTPException:
        raise
    except ValueError as e:
        # Validation errors from metasploit module
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to execute command in session {id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to execute command: {str(e)}"
        )


@app.websocket("/api/metasploit/sessions/{id}/stream")
async def stream_session_output(websocket: WebSocket, id: str):
    """
    WebSocket endpoint for streaming real-time output from a Metasploit session.

    Establishes a WebSocket connection and continuously streams session output
    to the client. The stream remains active until the client disconnects or
    the session becomes inactive.

    Args:
        websocket: WebSocket connection object
        id: The Metasploit session ID to stream output from

    Protocol:
        - Client connects to WebSocket with Authorization header
        - Server sends JSON messages with output: {"type": "output", "data": "..."}
        - Server sends errors: {"type": "error", "message": "..."}
        - Server sends status updates: {"type": "status", "message": "..."}
        - Connection closes when session ends or client disconnects
    """
    # WebSocket authentication: Check for Bearer token in headers
    auth_header = websocket.headers.get("authorization") or websocket.headers.get("Authorization")
    if not auth_header:
        await websocket.close(code=1008, reason="Missing authentication token")
        return

    # Validate Bearer token format
    if not auth_header.startswith("Bearer "):
        await websocket.close(code=1008, reason="Invalid authentication format")
        return

    token = auth_header[7:]  # Remove "Bearer " prefix
    if not token or len(token.strip()) == 0:
        await websocket.close(code=1008, reason="Invalid authentication token")
        return

    # Token validated, accept connection
    await websocket.accept()

    try:
        # Validate session exists
        from ..metasploit import get_msf_client

        client = await get_msf_client()

        # Get session object
        def _get_session():
            """Get the session object in thread."""
            try:
                sessions_dict = client.sessions.list
                if not sessions_dict or id not in sessions_dict:
                    return None
                return client.sessions.session(id)
            except Exception as e:
                logger.error(f"Failed to get session {id}: {e}")
                return None

        session = await asyncio.to_thread(_get_session)

        if not session:
            await websocket.send_json({
                "type": "error",
                "message": f"Session {id} not found or inactive"
            })
            await websocket.close()
            return

        # Send initial connection confirmation
        await websocket.send_json({
            "type": "status",
            "message": f"Connected to session {id}"
        })

        # Stream output in a loop
        # Note: pymetasploit3 doesn't have a native streaming API,
        # so we poll for new output at regular intervals
        last_output = ""
        poll_interval = 0.5  # Poll every 500ms

        while True:
            try:
                # Check if client sent a message (could be a ping or close signal)
                try:
                    # Non-blocking receive with timeout
                    message = await asyncio.wait_for(
                        websocket.receive_text(),
                        timeout=poll_interval
                    )
                    # If client sends "ping", respond with "pong"
                    if message == "ping":
                        await websocket.send_json({"type": "pong"})
                except asyncio.TimeoutError:
                    # No message received, continue polling for output
                    pass

                # Read session output in thread pool
                def _read_output():
                    """Read current session output."""
                    try:
                        # Session's read() method gets current output buffer
                        # Note: This may vary depending on session type
                        if hasattr(session, 'read'):
                            return session.read()
                        else:
                            # For sessions without read(), we can't stream
                            return None
                    except Exception as e:
                        logger.error(f"Error reading session output: {e}")
                        return None

                current_output = await asyncio.to_thread(_read_output)

                # If we got new output, send it to the client
                if current_output and current_output != last_output:
                    # Send only the new portion
                    if last_output and current_output.startswith(last_output):
                        new_data = current_output[len(last_output):]
                    else:
                        new_data = current_output

                    if new_data:
                        await websocket.send_json({
                            "type": "output",
                            "data": new_data
                        })

                    last_output = current_output

                # Small delay to prevent excessive polling
                await asyncio.sleep(poll_interval)

            except WebSocketDisconnect:
                logger.info(f"WebSocket disconnected for session {id}")
                break
            except Exception as e:
                logger.error(f"Error in WebSocket stream for session {id}: {e}")
                try:
                    await websocket.send_json({
                        "type": "error",
                        "message": str(e)
                    })
                except:
                    # Connection may be broken
                    pass
                break

    except WebSocketDisconnect:
        logger.info(f"WebSocket connection closed for session {id}")
    except Exception as e:
        logger.error(f"Failed to establish WebSocket stream for session {id}: {e}")
        try:
            await websocket.send_json({
                "type": "error",
                "message": str(e)
            })
            await websocket.close()
        except:
            # Connection may already be closed
            pass


# --- Prompts ---


@app.get("/prompts", tags=["Prompts"], response_model=list[PromptInfo])
async def list_prompts():
    """
    List all available prompts with metadata.

    Returns prompts organized by category (supervisor, triage, specialist)
    with information about which have custom overrides.
    """
    return prompt_store.list_prompts()


@app.get("/prompts/{prompt_id}", tags=["Prompts"], response_model=PromptContent)
async def get_prompt(prompt_id: str):
    """
    Get a specific prompt's content.

    Returns the custom override if one exists, otherwise the default.
    Includes variable placeholders and metadata.
    """
    try:
        return prompt_store.get_prompt(prompt_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@app.put("/prompts/{prompt_id}", tags=["Prompts"], response_model=PromptContent)
async def update_prompt(prompt_id: str, data: PromptUpdate):
    """
    Update a prompt with custom content.

    The custom content will be used instead of the default.
    Use POST /prompts/{id}/reset to restore the default.
    """
    try:
        return prompt_store.update_prompt(prompt_id, data.content)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to update prompt {prompt_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/prompts/{prompt_id}/reset", tags=["Prompts"], response_model=PromptContent)
async def reset_prompt(prompt_id: str):
    """
    Reset a prompt to its default content.

    Removes any custom override and returns the default prompt.
    """
    try:
        return prompt_store.reset_prompt(prompt_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


# --- LiteLLM Models ---


class LiteLLMModel(BaseModel):
    """Model information from LiteLLM."""

    id: str
    name: str
    provider: Optional[str] = None
    available: bool = True


class LiteLLMModelAlias(BaseModel):
    """Model alias configuration."""

    alias: str
    model_id: str
    provider: Optional[str] = None


class LiteLLMFallbackChain(BaseModel):
    """Fallback chain configuration."""

    models: list[str]


@app.get("/litellm/models", tags=["LiteLLM"])
async def get_litellm_models():
    """
    Get available models from LiteLLM or configured providers.

    Attempts to fetch from LiteLLM if configured, otherwise returns
    a list of common models for configured API keys.
    """
    import httpx

    models: list[dict[str, Any]] = []
    settings = settings_store.load()

    # Try LiteLLM first
    litellm_url = settings.api_keys.litellm_base_url or os.getenv("LITELLM_BASE_URL")
    if litellm_url:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{litellm_url}/model/info")
                if response.status_code == 200:
                    data = response.json()
                    # LiteLLM returns model info in a specific format
                    if isinstance(data, dict) and "data" in data:
                        for model in data["data"]:
                            models.append(
                                {
                                    "id": model.get("id", model.get("model_name")),
                                    "name": model.get(
                                        "model_name", model.get("id", "Unknown")
                                    ),
                                    "provider": model.get("litellm_provider"),
                                    "available": True,
                                    "source": "litellm",
                                }
                            )
                        return {"models": models, "source": "litellm"}
        except Exception as e:
            logger.warning(f"Failed to fetch LiteLLM models: {e}")

    # Fall back to provider-specific models
    # OpenAI models
    if settings.api_keys.openai_key or os.getenv("OPENAI_API_KEY"):
        openai_models = [
            {"id": "gpt-4o", "name": "GPT-4o", "provider": "openai"},
            {"id": "gpt-4o-mini", "name": "GPT-4o Mini", "provider": "openai"},
            {"id": "gpt-4-turbo", "name": "GPT-4 Turbo", "provider": "openai"},
            {"id": "o1", "name": "o1", "provider": "openai"},
            {"id": "o1-mini", "name": "o1 Mini", "provider": "openai"},
            {"id": "o1-preview", "name": "o1 Preview", "provider": "openai"},
            {"id": "o4-mini", "name": "o4 Mini", "provider": "openai"},
        ]
        for m in openai_models:
            m["available"] = True
            m["source"] = "config"
        models.extend(openai_models)

    # OpenRouter models
    if settings.api_keys.openrouter_key or os.getenv("OPENROUTER_API_KEY"):
        openrouter_models = [
            {
                "id": "anthropic/claude-sonnet-4-20250514",
                "name": "Claude Sonnet 4",
                "provider": "openrouter/anthropic",
            },
            {
                "id": "anthropic/claude-3.5-sonnet",
                "name": "Claude 3.5 Sonnet",
                "provider": "openrouter/anthropic",
            },
            {
                "id": "anthropic/claude-3-opus",
                "name": "Claude 3 Opus",
                "provider": "openrouter/anthropic",
            },
            {
                "id": "openai/gpt-4o",
                "name": "GPT-4o (via OpenRouter)",
                "provider": "openrouter/openai",
            },
            {
                "id": "openai/o4-mini",
                "name": "o4 Mini (via OpenRouter)",
                "provider": "openrouter/openai",
            },
            {
                "id": "google/gemini-pro-1.5",
                "name": "Gemini Pro 1.5",
                "provider": "openrouter/google",
            },
            {
                "id": "meta-llama/llama-3.1-405b-instruct",
                "name": "Llama 3.1 405B",
                "provider": "openrouter/meta",
            },
        ]
        for m in openrouter_models:
            m["available"] = True
            m["source"] = "config"
        models.extend(openrouter_models)

    # Anthropic models (direct)
    if settings.api_keys.anthropic_key or os.getenv("ANTHROPIC_API_KEY"):
        anthropic_models = [
            {
                "id": "claude-sonnet-4-20250514",
                "name": "Claude Sonnet 4",
                "provider": "anthropic",
            },
            {
                "id": "claude-3-5-sonnet-20241022",
                "name": "Claude 3.5 Sonnet",
                "provider": "anthropic",
            },
            {
                "id": "claude-3-opus-20240229",
                "name": "Claude 3 Opus",
                "provider": "anthropic",
            },
            {
                "id": "claude-3-haiku-20240307",
                "name": "Claude 3 Haiku",
                "provider": "anthropic",
            },
        ]
        for m in anthropic_models:
            m["available"] = True
            m["source"] = "config"
        models.extend(anthropic_models)

    return {"models": models, "source": "config"}


@app.post("/litellm/test", tags=["LiteLLM"])
async def test_litellm_model(
    model_id: str = Query(..., description="Model ID to test"),
):
    """
    Test if a model is available and working.

    Makes a minimal API call to verify the model can be used.
    """
    import httpx

    # Try LiteLLM first
    litellm_url = os.getenv("LITELLM_BASE_URL")
    if litellm_url:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    f"{litellm_url}/chat/completions",
                    json={
                        "model": model_id,
                        "messages": [{"role": "user", "content": "test"}],
                        "max_tokens": 1,
                    },
                )
                if response.status_code == 200:
                    return {"valid": True, "model": model_id, "source": "litellm"}
                else:
                    return {
                        "valid": False,
                        "model": model_id,
                        "error": f"HTTP {response.status_code}",
                    }
        except Exception as e:
            return {"valid": False, "model": model_id, "error": str(e)}

    # Without LiteLLM, we can't easily test models
    return {
        "valid": None,
        "model": model_id,
        "message": "Cannot test without LiteLLM. Configure LITELLM_BASE_URL to enable.",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)

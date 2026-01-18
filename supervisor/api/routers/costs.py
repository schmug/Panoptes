"""
Cost tracking endpoints.

Provides REST API for viewing cost and token usage data across sessions.
Tracks LLM API costs for supervisor, subagents, and supporting operations
like summarization and triage.
"""

from pathlib import Path

from fastapi import APIRouter, HTTPException

from ..registry import registry
from ...cost_tracking import load_session_costs, format_cost, format_tokens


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


router = APIRouter()


@router.get("/sessions/{session_id}/costs", tags=["Costs"])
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

    return cost_data


@router.get("/costs/summary", tags=["Costs"])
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

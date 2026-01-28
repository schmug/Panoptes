"""
TODO management endpoints.

Provides REST API for managing hierarchical TODO lists for supervisor sessions.
Supports getting TODO lists and updating them with various actions (add, update,
remove, complete, add_subtask).
"""

import json
from pathlib import Path

from fastapi import APIRouter, HTTPException

from ..models import TodoUpdate
from ..registry import registry
from ...security_utils import validate_path_component

router = APIRouter()


@router.get("/sessions/{session_id}/todos", tags=["TODOs"])
async def get_todos(session_id: str):
    """Get TODO list for a session."""
    validate_path_component(session_id, "session_id")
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


@router.post("/sessions/{session_id}/todos", tags=["TODOs"])
async def update_todo(session_id: str, data: TodoUpdate):
    """Update TODO list for a session."""
    validate_path_component(session_id, "session_id")
    orchestrator = registry.get_session(session_id)
    if not orchestrator:
        raise HTTPException(
            status_code=404, detail="Active session not found for modification"
        )

    result = await orchestrator.tools.handle_tool_call(
        "update_supervisor_todo", data.dict()
    )
    return {"result": result}

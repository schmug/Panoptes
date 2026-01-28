"""
Notes management endpoints.

Provides REST API for creating and retrieving notes for supervisor sessions.
Notes are stored as individual text files in the session's notes directory.
"""

from pathlib import Path

from fastapi import APIRouter, HTTPException

from ..models import NoteCreate
from ..registry import registry
from ...security_utils import validate_path_component

router = APIRouter()


@router.post("/sessions/{session_id}/notes", tags=["Notes"])
async def create_note(session_id: str, data: NoteCreate):
    """Create a note for a session."""
    validate_path_component(session_id, "session_id")
    orchestrator = registry.get_session(session_id)
    if not orchestrator:
        raise HTTPException(status_code=404, detail="Active session not found")

    result = await orchestrator.tools.handle_tool_call(
        "write_supervisor_note", {"content": data.content}
    )
    return {"result": result}


@router.get("/sessions/{session_id}/notes", tags=["Notes"])
async def get_notes(session_id: str):
    """Get all notes for a session."""
    validate_path_component(session_id, "session_id")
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

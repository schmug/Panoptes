import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import aiofiles


class NotesToolHandler:
    """Handler for supervisor notes functionality."""

    def __init__(self, session_dir: Path):
        self.session_dir = session_dir
        self.notes_dir = session_dir / "supervisor_notes"
        self.notes_dir.mkdir(exist_ok=True)

    def get_tool_definitions(self) -> List[Dict[str, Any]]:
        """Get OpenAI-compatible tool definitions for notes operations."""
        return [
            {
                "type": "function",
                "function": {
                    "name": "write_supervisor_note",
                    "description": "Write a note for future reference",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "content": {
                                "type": "string",
                                "description": "Content to write to the note",
                            }
                        },
                        "required": ["content"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "read_supervisor_notes",
                    "description": "Read all supervisor notes taken during this session",
                    "parameters": {"type": "object", "properties": {}, "required": []},
                },
            },
        ]

    async def write_supervisor_note(self, args: Dict[str, Any]) -> str:
        """Write a supervisor note."""
        content = args["content"]
        timestamp = datetime.now(timezone.utc)

        # Generate timestamped filename
        filename = f"note_{timestamp.strftime('%Y%m%d_%H%M%S')}.txt"
        note_path = self.notes_dir / filename

        note_content = f"[{timestamp.strftime('%Y-%m-%d %H:%M:%S UTC')}] {content}\n"

        try:
            async with aiofiles.open(note_path, "w") as f:
                await f.write(note_content)

            logging.info(f"📝 Supervisor wrote note: {filename}")
            return f"✅ Note written to {filename}"
        except Exception as e:
            return f"❌ Failed to write note: {e}"

    async def read_supervisor_notes(self, args: Dict[str, Any]) -> str:
        """Read all supervisor notes."""
        try:
            notes = []

            # Get all .txt files in notes directory, sorted by name (which includes timestamp)
            note_files = sorted(self.notes_dir.glob("note_*.txt"))

            if not note_files:
                return "No supervisor notes yet."

            for note_file in note_files:
                async with aiofiles.open(note_file, "r") as f:
                    content = await f.read()
                    notes.append(content.strip())

            return "\n".join(notes)
        except Exception as e:
            return f"❌ Failed to read notes: {e}"

    async def handle_tool_call(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """Handle a notes-related tool call."""
        if tool_name == "write_supervisor_note":
            return await self.write_supervisor_note(arguments)
        elif tool_name == "read_supervisor_notes":
            return await self.read_supervisor_notes(arguments)
        else:
            raise ValueError(f"Unknown notes tool: {tool_name}")

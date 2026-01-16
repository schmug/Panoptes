"""
Session management tools for finishing and cleanup operations.
"""

import logging
from pathlib import Path
from typing import Dict, Any, List, Optional

from .base import BaseToolHandler, ToolResult


class SessionToolHandler(BaseToolHandler):
    """Handler for session management operations."""

    def __init__(
        self,
        session_dir: Path,
        config: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ):
        """
        Initialize the session tool handler.

        Args:
            session_dir: Path to the supervisor session directory
            config: Optional configuration dictionary
            **kwargs: Additional handler-specific arguments
        """
        super().__init__(session_dir, config, **kwargs)

    def get_tool_name(self) -> str:
        """Return the name identifier for this tool handler."""
        return "session_tools"

    def get_tool_schemas(self) -> List[Dict[str, Any]]:
        """
        Return all session management tool schemas.

        Returns:
            List of OpenAI function schemas
        """
        return [
            {
                "type": "function",
                "function": {
                    "name": "finished",
                    "description": "Complete the supervisor session and clean up all instances",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "finish_reason": {
                                "type": "string",
                                "description": "Description of why the session is finishing",
                            }
                        },
                        "required": ["finish_reason"],
                    },
                },
            }
        ]

    async def execute(self, **kwargs: Any) -> ToolResult:
        """Execute the tool - not used, handle_tool_call is used instead."""
        raise NotImplementedError(
            "Use handle_tool_call for session tool execution"
        )

    def get_tool_schema(self) -> Dict[str, Any]:
        """Return the OpenAI function schema - not used, get_tool_schemas is used instead."""
        raise NotImplementedError(
            "Use get_tool_schemas for session tool schemas"
        )

    async def handle_tool_call(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """
        Handle a session tool call.

        Args:
            tool_name: Name of the tool to execute
            arguments: Tool arguments

        Returns:
            String result message
        """
        if tool_name == "finished":
            return await self._finished(arguments)
        else:
            return f"Unknown session tool: {tool_name}"

    async def _finished(self, args: Dict[str, Any]) -> str:
        """Complete the supervisor session and trigger cleanup."""
        finish_reason = args["finish_reason"]

        logging.info(f"🏁 Supervisor session finishing: {finish_reason}")

        # Signal to the orchestrator that we're done
        # This will be handled by the orchestrator checking the result
        return f"✅ Session completed: {finish_reason}"

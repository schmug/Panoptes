"""
Base tool handler interface for supervisor tools.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, Any, Optional, Tuple
from pathlib import Path


@dataclass
class ToolResult:
    """Result of a tool execution."""

    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class BaseToolHandler(ABC):
    """Base class for all supervisor tool handlers."""

    def __init__(
        self,
        session_dir: Path,
        config: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ):
        """
        Initialize the tool handler.

        Args:
            session_dir: Path to the supervisor session directory
            config: Optional configuration dictionary
            **kwargs: Additional handler-specific arguments
        """
        self.session_dir = session_dir
        self.config = config or {}
        # Store additional kwargs for subclass-specific dependencies
        for key, value in kwargs.items():
            setattr(self, key, value)

    @abstractmethod
    def get_tool_name(self) -> str:
        """Return the name identifier for this tool."""
        pass

    @abstractmethod
    async def execute(self, **kwargs: Any) -> ToolResult:
        """
        Execute the tool with the given parameters.

        Args:
            **kwargs: Tool-specific parameters

        Returns:
            ToolResult with execution results
        """
        pass

    @abstractmethod
    def get_tool_schema(self) -> Dict[str, Any]:
        """
        Return the OpenAI function schema for this tool.

        Returns:
            Dictionary conforming to OpenAI function calling schema
        """
        pass

    def validate_params(self, params: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """
        Validate tool parameters before execution.

        Args:
            params: Parameters to validate

        Returns:
            Tuple of (is_valid, error_message)
        """
        # Default implementation - subclasses can override
        return True, None

    async def log_execution(self, params: Dict[str, Any], result: ToolResult) -> None:
        """
        Log the tool execution attempt.

        Args:
            params: Execution parameters
            result: Execution result
        """
        import aiofiles
        import json
        from datetime import datetime, timezone

        log_file = self.session_dir / f"{self.get_tool_name()}_executions.log"
        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "tool": self.get_tool_name(),
            "params": params,
            "result": {
                "success": result.success,
                "message": result.message,
                "data": result.data,
                "error": result.error,
            },
        }

        try:
            async with aiofiles.open(log_file, "a") as f:
                await f.write(json.dumps(log_entry) + "\n")
        except Exception as e:
            import logging

            logging.error(
                f"Failed to log tool execution for {self.get_tool_name()}: {e}"
            )

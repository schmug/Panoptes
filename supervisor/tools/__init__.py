"""
Modular tool system for supervisor operations.

This module provides a flexible framework for handling supervisor tools,
allowing for domain-specific organization and easier maintenance.
"""

from .base import BaseToolHandler, ToolResult
from .instance_tools import InstanceToolHandler
from .notes_tools import NotesToolHandler
from .todo_tools import TodoToolHandler
from .submission_tools import SubmissionToolHandler
from .nuclei_tools import NucleiToolHandler
from .conversation_tools import ConversationToolHandler
from .web_search_tools import WebSearchToolHandler
from .session_tools import SessionToolHandler
from .coordinator import SupervisorTools

__all__ = [
    "BaseToolHandler",
    "ToolResult",
    "SupervisorTools",
    "InstanceToolHandler",
    "NotesToolHandler",
    "TodoToolHandler",
    "SubmissionToolHandler",
    "NucleiToolHandler",
    "ConversationToolHandler",
    "WebSearchToolHandler",
    "SessionToolHandler",
]

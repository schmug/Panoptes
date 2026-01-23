"""
Conversation history tools for reading and searching supervisor conversations.
"""

import json
import logging
import re
from pathlib import Path
from typing import Dict, Any, List, Optional
import aiofiles

from .base import BaseToolHandler, ToolResult


class ConversationToolHandler(BaseToolHandler):
    """Handler for conversation history operations."""

    def __init__(
        self,
        session_dir: Path,
        config: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ):
        """
        Initialize the conversation tool handler.

        Args:
            session_dir: Path to the supervisor session directory
            config: Optional configuration dictionary
            **kwargs: Should include context_manager (for tokenizer)
        """
        super().__init__(session_dir, config, **kwargs)
        self.context_manager = kwargs.get("context_manager")

    def get_tool_name(self) -> str:
        """Return the name identifier for this tool handler."""
        return "conversation_tools"

    def get_tool_schemas(self) -> List[Dict[str, Any]]:
        """
        Return all conversation tool schemas.

        Returns:
            List of OpenAI function schemas
        """
        return [
            {
                "type": "function",
                "function": {
                    "name": "read_supervisor_conversation",
                    "description": "Read the full supervisor conversation history",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "tail_lines": {
                                "type": "number",
                                "description": "Number of recent lines to show (optional, shows all if not specified)",
                            },
                            "from_iteration": {
                                "type": "number",
                                "description": "Start reading from this iteration number (optional)",
                            },
                            "to_iteration": {
                                "type": "number",
                                "description": "Stop reading at this iteration number (optional)",
                            },
                        },
                        "required": [],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "search_supervisor_history",
                    "description": "Search within supervisor conversation history for specific content",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "Search query (supports regex patterns)",
                            },
                            "context_lines": {
                                "type": "number",
                                "description": "Number of context lines to show around matches (default: 3)",
                            },
                            "case_sensitive": {
                                "type": "boolean",
                                "description": "Whether search should be case sensitive (default: false)",
                            },
                        },
                        "required": ["query"],
                    },
                },
            },
        ]

    async def execute(self, **kwargs: Any) -> ToolResult:
        """Execute the tool - not used, handle_tool_call is used instead."""
        raise NotImplementedError(
            "Use handle_tool_call for conversation tool execution"
        )

    def get_tool_schema(self) -> Dict[str, Any]:
        """Return the OpenAI function schema - not used, get_tool_schemas is used instead."""
        raise NotImplementedError("Use get_tool_schemas for conversation tool schemas")

    async def handle_tool_call(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """
        Handle a conversation tool call.

        Args:
            tool_name: Name of the tool to execute
            arguments: Tool arguments

        Returns:
            String result message
        """
        if tool_name == "read_supervisor_conversation":
            return await self._read_supervisor_conversation(arguments)
        elif tool_name == "search_supervisor_history":
            return await self._search_supervisor_history(arguments)
        else:
            return f"Unknown conversation tool: {tool_name}"

    async def _read_supervisor_conversation(self, args: Dict[str, Any]) -> str:
        """Read the full supervisor conversation history."""
        tail_lines = args.get("tail_lines")
        from_iteration = args.get("from_iteration")
        to_iteration = args.get("to_iteration")

        try:
            # Read conversation history files
            conversation_files = []

            if from_iteration is not None and to_iteration is not None:
                # Read specific iteration range
                for i in range(from_iteration, to_iteration + 1):
                    iteration_file = (
                        self.session_dir / f"supervisor_iteration_{i:03d}.json"
                    )
                    if iteration_file.exists():
                        conversation_files.append(iteration_file)
            else:
                # Read all iteration files
                conversation_files = sorted(
                    self.session_dir.glob("supervisor_iteration_*.json")
                )

            if not conversation_files:
                return "No supervisor conversation history found."

            # Collect conversation content
            all_content = []

            for file_path in conversation_files:
                async with aiofiles.open(file_path, "r") as f:
                    data = json.loads(await f.read())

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
                                func_name = tool_call.get("function", {}).get(
                                    "name", ""
                                )
                                func_args = tool_call.get("function", {}).get(
                                    "arguments", ""
                                )
                                all_content.append(
                                    f"  TOOL_CALL: {func_name}({func_args})"
                                )
                    elif role == "tool":
                        tool_id = msg.get("tool_call_id", "unknown")
                        all_content.append(f"TOOL_RESULT[{tool_id}]: {content}")

                all_content.append("")  # Empty line between iterations

            # Apply tail_lines if specified
            if tail_lines:
                all_content = all_content[-tail_lines:]

            result = "\n".join(all_content)
            return result if result.strip() else "No conversation content found."

        except Exception as e:
            return f"❌ Error reading supervisor conversation: {e}"

    async def _search_supervisor_history(self, args: Dict[str, Any]) -> str:
        """Search within supervisor conversation history using ripgrep-style functionality."""
        query = args["query"]
        context_lines = args.get("context_lines", 3)
        case_sensitive = args.get("case_sensitive", False)

        try:
            # Get all conversation history files
            conversation_files = sorted(
                self.session_dir.glob("supervisor_iteration_*.json")
            )

            if not conversation_files:
                return "No supervisor conversation history to search."

            matches = []

            for file_path in conversation_files:
                async with aiofiles.open(file_path, "r") as f:
                    data = json.loads(await f.read())

                iteration = data.get("iteration", 0)
                timestamp = data.get("timestamp", "unknown")
                conversation_history = data.get("conversation_history", [])

                # Convert conversation to searchable text
                searchable_lines = [f"=== Iteration {iteration} ({timestamp}) ==="]

                for msg_idx, msg in enumerate(conversation_history):
                    role = msg.get("role", "unknown")
                    content = msg.get("content", "")

                    searchable_lines.append(f"[{msg_idx}] {role.upper()}: {content}")

                    # Add tool calls as searchable content
                    if "tool_calls" in msg:
                        for tool_call in msg["tool_calls"]:
                            func_name = tool_call.get("function", {}).get("name", "")
                            func_args = tool_call.get("function", {}).get(
                                "arguments", ""
                            )
                            searchable_lines.append(
                                f"[{msg_idx}] TOOL_CALL: {func_name}({func_args})"
                            )

                # Search through lines
                flags = 0 if case_sensitive else re.IGNORECASE

                try:
                    pattern = re.compile(query, flags)
                except re.error:
                    # If regex fails, treat as literal string
                    pattern = re.compile(re.escape(query), flags)

                for line_idx, line in enumerate(searchable_lines):
                    if pattern.search(line):
                        # Found a match, collect context
                        start_idx = max(0, line_idx - context_lines)
                        end_idx = min(
                            len(searchable_lines), line_idx + context_lines + 1
                        )

                        context_block = []
                        for ctx_idx in range(start_idx, end_idx):
                            prefix = ">>> " if ctx_idx == line_idx else "    "
                            context_block.append(f"{prefix}{searchable_lines[ctx_idx]}")

                        matches.append(
                            {
                                "file": file_path.name,
                                "iteration": iteration,
                                "line_number": line_idx,
                                "context": "\n".join(context_block),
                            }
                        )

            if not matches:
                return f"No matches found for query: {query}"

            # Limit results to prevent token overflow - use context manager's tokenizer
            max_tokens = 10000  # Token limit for search results
            current_tokens = 0

            result_lines = [f"Found {len(matches)} matches for: {query}", ""]
            if self.context_manager:
                current_tokens += len(
                    self.context_manager.tokenizer.encode(result_lines[0])
                )

            included_matches = 0
            for match in matches:
                header = f"📁 {match['file']} (iteration {match['iteration']}, line {match['line_number']}):"
                context = match["context"]

                # Calculate tokens for this match
                match_text = f"{header}\n{context}\n"
                if self.context_manager:
                    match_tokens = len(
                        self.context_manager.tokenizer.encode(match_text)
                    )

                    # Stop if adding this match would exceed our token budget
                    if current_tokens + match_tokens > max_tokens:
                        break

                    current_tokens += match_tokens

                result_lines.append(header)
                result_lines.append(context)
                result_lines.append("")
                included_matches += 1

            if included_matches < len(matches):
                result_lines.append(
                    f"... and {len(matches) - included_matches} more matches (truncated to stay within token limit)"
                )

            return "\n".join(result_lines)

        except Exception as e:
            return f"❌ Error searching supervisor history: {e}"

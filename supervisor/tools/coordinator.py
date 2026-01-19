import asyncio
import json
import logging
import os
import re
import uuid
import tiktoken
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Any, List, Tuple, Optional
import aiofiles

from ..nuclei import (
    DEFAULT_MAX_FINDINGS,
    DEFAULT_RATE_LIMIT_SECONDS,
    DEFAULT_TIMEOUT_SECONDS,
    resolve_target,
    run_nuclei_scan,
)
from .instance_tools import InstanceToolHandler
from .notes_tools import NotesToolHandler
from .todo_tools import TodoToolHandler
from .submission_tools import SubmissionToolHandler
from .nuclei_tools import NucleiToolHandler
from .conversation_tools import ConversationToolHandler
from .web_search_tools import WebSearchToolHandler
from .session_tools import SessionToolHandler


class SupervisorTools:
    def __init__(
        self,
        instance_manager,
        log_reader,
        session_dir: Path,
        context_manager=None,
        benchmark_mode=False,
        triage_manager=None,
        submission_config=None,
        orchestrator=None,
    ):
        self.instance_manager = instance_manager
        self.log_reader = log_reader
        self.session_dir = session_dir
        self.context_manager = context_manager
        self.benchmark_mode = benchmark_mode
        self.triage_manager = triage_manager
        self.submission_config = submission_config or {}
        self.orchestrator = orchestrator
        self.notes_dir = session_dir / "supervisor_notes"
        self.notes_dir.mkdir(exist_ok=True)
        self.todo_file = session_dir / "supervisor_todo.json"
        self.tokenizer = tiktoken.get_encoding("o200k_base")
        self._nuclei_last_run_at: datetime | None = None

        # Initialize submission handlers
        self._init_submission_handlers()

        # Initialize tool handlers
        self._init_tool_handlers()

    def _init_submission_handlers(self):
        """Initialize submission handlers based on config."""
        from ..submissions.registry import registry
        from ..submissions import CTFSubmissionHandler, VulnerabilitySubmissionHandler

        # Register handlers
        registry.register("ctf", CTFSubmissionHandler)
        registry.register("vulnerability", VulnerabilitySubmissionHandler)

        # Create handler instance if benchmark mode is enabled
        self.submission_handler = None
        if self.benchmark_mode:
            submission_type = self.submission_config.get(
                "type", "vulnerability"
            )  # Default to vulnerability for backwards compatibility
            self.submission_handler = registry.create_handler(
                submission_type, self.session_dir, self.submission_config
            )

    def _init_tool_handlers(self):
        """Initialize tool handler instances for each domain."""
        # Instance management tools
        self.instance_tools = InstanceToolHandler(
            session_dir=self.session_dir,
            config=None,
            instance_manager=self.instance_manager,
            log_reader=self.log_reader,
            tokenizer=self.tokenizer,
        )

        # Notes tools
        self.notes_tools = NotesToolHandler(session_dir=self.session_dir)

        # TODO tools
        self.todo_tools = TodoToolHandler(session_dir=self.session_dir)

        # Submission tools
        self.submission_tools = SubmissionToolHandler(
            session_dir=self.session_dir,
            config=None,
            benchmark_mode=self.benchmark_mode,
            triage_manager=self.triage_manager,
            submission_handler=self.submission_handler,
            orchestrator=self.orchestrator,
        )

        # Nuclei scanning tools
        self.nuclei_tools = NucleiToolHandler(
            session_dir=self.session_dir,
            config=None,
            orchestrator=self.orchestrator,
        )

        # Conversation history tools
        self.conversation_tools = ConversationToolHandler(
            session_dir=self.session_dir,
            config=None,
            context_manager=self.context_manager,
        )

        # Web search tools
        self.web_search_tools = WebSearchToolHandler(
            session_dir=self.session_dir,
            config=None,
            orchestrator=self.orchestrator,
        )

        # Session management tools
        self.session_tools = SessionToolHandler(
            session_dir=self.session_dir,
            config=None,
        )

    def _count_text_tokens(self, text: str) -> int:
        """Count tokens in a text string."""
        return len(self.tokenizer.encode(text))

    def _get_tooling_config(self) -> Dict[str, Any]:
        if self.orchestrator and isinstance(self.orchestrator.config, dict):
            tooling = self.orchestrator.config.get("tools")
            if isinstance(tooling, dict):
                return tooling
        return {}

    def _resolve_openai_api_key(self) -> Optional[str]:
        env_key = os.getenv("OPENAI_API_KEY")
        if env_key:
            return env_key
        try:
            from ..api.settings import settings_store
        except Exception:
            return None
        settings = settings_store.load()
        return settings.api_keys.openai_key or None

    def _web_search_enabled(self) -> bool:
        tooling = self._get_tooling_config()
        if not tooling:
            return True
        value = tooling.get("web_search", True)
        if isinstance(value, dict):
            return bool(value.get("enabled", True))
        return bool(value)

    def _web_search_available(self) -> bool:
        return self._web_search_enabled() and bool(self._resolve_openai_api_key())

    def _smart_truncate_logs(self, logs: str, max_tokens: int) -> str:
        """Intelligently truncate logs to fit within token limit, preserving recent content."""
        if not logs:
            return logs

        # Bolt optimization: Pre-slice very large logs
        # 1 token is usually ~4 chars.
        # 20 chars per token is an extremely conservative upper bound.
        # If we have more chars than max_tokens * 20, we can safely discard the beginning
        # without needing to count tokens or split lines for the whole file.
        estimated_chars_needed = max_tokens * 20
        was_pre_truncated = False

        if len(logs) > estimated_chars_needed:
            # Find a safe cutoff point
            cutoff_index = len(logs) - estimated_chars_needed
            # Adjust to next newline to keep lines intact
            # We search for newline after the cutoff
            next_newline = logs.find("\n", cutoff_index)
            if next_newline != -1:
                logs = logs[next_newline + 1 :]
                was_pre_truncated = True

        current_tokens = self._count_text_tokens(logs)
        if current_tokens <= max_tokens:
            # If we pre-truncated, we must add the truncation message
            if was_pre_truncated:
                truncation_msg = "[... earlier logs truncated due to token limit]"
                return truncation_msg + "\n\n" + logs
            return logs

        lines = logs.split("\n")
        if not lines:
            return logs

        truncated_lines = []
        running_tokens = 0

        truncation_msg = "[... earlier logs truncated due to token limit]"
        truncation_tokens = self._count_text_tokens(truncation_msg)
        available_tokens = max_tokens - truncation_tokens

        for line in reversed(lines):
            line_tokens = self._count_text_tokens(line + "\n")
            if running_tokens + line_tokens > available_tokens:
                break
            # Bolt optimization: Append to list then reverse at end instead of insert(0)
            # This changes complexity from O(N^2) to O(N)
            truncated_lines.append(line)
            running_tokens += line_tokens

        # Restore original order
        truncated_lines.reverse()

        if len(truncated_lines) < len(lines) or was_pre_truncated:
            truncated_logs = truncation_msg + "\n\n" + "\n".join(truncated_lines)
        else:
            truncated_logs = "\n".join(truncated_lines)

        return truncated_logs

    def get_tool_definitions(self) -> List[Dict[str, Any]]:
        """Get OpenAI-compatible tool definitions from all tool handlers."""
        tools = []

        # Collect tool definitions from all handlers
        # Instance management tools
        tools.extend(self.instance_tools.get_tool_schemas())

        # Notes tools
        tools.extend(self.notes_tools.get_tool_definitions())

        # TODO tools
        tools.extend(self.todo_tools.get_tool_definitions())

        # Conversation history tools
        tools.extend(self.conversation_tools.get_tool_schemas())

        # Nuclei scanning tools
        tools.extend(self.nuclei_tools.get_tool_schemas())

        # Web search tools
        tools.extend(self.web_search_tools.get_tool_schemas())

        # Session management tools
        tools.extend(self.session_tools.get_tool_schemas())

        # Submission tools (conditionally includes different tools based on mode)
        tools.extend(self.submission_tools.get_tool_schemas())

        return tools

    async def handle_tool_call(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """Handle a supervisor tool call by delegating to appropriate handler."""
        try:
            # Define tool name to handler mapping
            # Instance management tools
            instance_tools = {
                "spawn_codex",
                "spawn_sec_gemini",
                "terminate_instance",
                "send_followup",
                "list_instances",
                "read_instance_logs",
                "wait_for_instance",
            }

            # Notes tools
            notes_tools = {"write_supervisor_note", "read_supervisor_notes"}

            # TODO tools
            todo_tools = {"update_supervisor_todo", "read_supervisor_todo"}

            # Conversation tools
            conversation_tools = {"read_supervisor_conversation", "search_supervisor_history"}

            # Nuclei scanning tools
            nuclei_tools = {"run_nuclei_scan"}

            # Web search tools
            web_search_tools = {"web_search"}

            # Session management tools
            session_tools = {"finished"}

            # Submission tools (includes "submit" and benchmark mode submission tools)
            submission_tools = {"submit"}

            # Delegate to appropriate handler
            if tool_name in instance_tools:
                return await self.instance_tools.handle_tool_call(tool_name, arguments)
            elif tool_name in notes_tools:
                return await self.notes_tools.handle_tool_call(tool_name, arguments)
            elif tool_name in todo_tools:
                return await self.todo_tools.handle_tool_call(tool_name, arguments)
            elif tool_name in conversation_tools:
                return await self.conversation_tools.handle_tool_call(tool_name, arguments)
            elif tool_name in nuclei_tools:
                return await self.nuclei_tools.handle_tool_call(tool_name, arguments)
            elif tool_name in web_search_tools:
                return await self.web_search_tools.handle_tool_call(tool_name, arguments)
            elif tool_name in session_tools:
                return await self.session_tools.handle_tool_call(tool_name, arguments)
            elif tool_name in submission_tools:
                return await self.submission_tools.handle_tool_call(tool_name, arguments)
            else:
                # Try submission handler for benchmark mode tools (e.g., submit_ctf_flag)
                # The submission_tools handler checks this internally
                result = await self.submission_tools.handle_tool_call(tool_name, arguments)
                # If it returns "Unknown submission tool", then it's truly unknown
                if result.startswith("Unknown submission tool:"):
                    return f"Unknown tool: {tool_name}"
                return result
        except Exception as e:
            import traceback

            logging.error(f"Error in tool {tool_name}: {e}")
            logging.error(f"Full traceback: {traceback.format_exc()}")
            return f"Error in tool {tool_name}: {e}\n\nFull traceback:\n{traceback.format_exc()}"

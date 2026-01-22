"""
Instance management tools for spawning, controlling, and monitoring codex instances.
"""

import asyncio
import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional
import aiofiles

from .base import BaseToolHandler, ToolResult


class InstanceToolHandler(BaseToolHandler):
    """Handler for instance management operations."""

    def __init__(
        self,
        session_dir: Path,
        config: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ):
        """
        Initialize the instance tool handler.

        Args:
            session_dir: Path to the supervisor session directory
            config: Optional configuration dictionary
            **kwargs: Should include instance_manager, log_reader, and tokenizer
        """
        super().__init__(session_dir, config, **kwargs)
        # These are required dependencies from SupervisorTools
        self.instance_manager = kwargs.get("instance_manager")
        self.log_reader = kwargs.get("log_reader")
        self.tokenizer = kwargs.get("tokenizer")

        if not self.instance_manager:
            raise ValueError("instance_manager is required for InstanceToolHandler")
        if not self.log_reader:
            raise ValueError("log_reader is required for InstanceToolHandler")
        if not self.tokenizer:
            raise ValueError("tokenizer is required for InstanceToolHandler")

    def get_tool_name(self) -> str:
        """Return the name identifier for this tool handler."""
        return "instance_tools"

    def get_tool_schemas(self) -> List[Dict[str, Any]]:
        """
        Return all instance management tool schemas.

        Returns:
            List of OpenAI function schemas
        """
        return [
            {
                "type": "function",
                "function": {
                    "name": "spawn_codex",
                    "description": "Spawn a new codex instance with a specific task",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "instance_id": {
                                "type": "string",
                                "description": "Unique identifier for this instance",
                            },
                            "task_description": {
                                "type": "string",
                                "description": "Task for this codex instance to work on",
                            },
                            "duration_minutes": {
                                "type": "number",
                                "description": "Max runtime for this instance (optional, default: 60)",
                            },
                        },
                        "required": ["instance_id", "task_description"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "spawn_sec_gemini",
                    "description": "Spawn a new Sec-Gemini session for threat intelligence or security analysis",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "instance_id": {
                                "type": "string",
                                "description": "Unique identifier for this Sec-Gemini session",
                            },
                            "task_description": {
                                "type": "string",
                                "description": "Task for Sec-Gemini to analyze",
                            },
                            "duration_minutes": {
                                "type": "number",
                                "description": "Max runtime for this session (optional, default: 60)",
                            },
                            "model": {
                                "type": "string",
                                "description": "Sec-Gemini model ID override (optional)",
                            },
                            "log_sqlite_path": {
                                "type": "string",
                                "description": "Optional SQLite log store path for log reasoning",
                            },
                            "log_sample_size": {
                                "type": "number",
                                "description": "Number of log records to sample when building log tools (default: 2)",
                            },
                            "allow_followup": {
                                "type": "boolean",
                                "description": "Keep session open for followups after the initial response",
                            },
                            "attachments": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Optional file paths to attach to the Sec-Gemini session",
                            },
                            "agents_config": {
                                "type": "object",
                                "description": "Optional Sec-Gemini agents_config override",
                            },
                        },
                        "required": ["instance_id", "task_description"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "terminate_instance",
                    "description": "Terminate a specific codex instance",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "instance_id": {
                                "type": "string",
                                "description": "ID of the instance to terminate",
                            }
                        },
                        "required": ["instance_id"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "send_followup",
                    "description": "Send a followup message to continue conversation with a specific codex instance",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "instance_id": {
                                "type": "string",
                                "description": "ID of the instance to send followup to",
                            },
                            "message": {
                                "type": "string",
                                "description": "Followup message to continue the conversation",
                            },
                        },
                        "required": ["instance_id", "message"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "list_instances",
                    "description": "Get status of all active codex instances",
                    "parameters": {"type": "object", "properties": {}, "required": []},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "read_instance_logs",
                    "description": "Read conversation logs from a specific codex instance",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "instance_id": {
                                "type": "string",
                                "description": "ID of the instance to read logs from",
                            },
                            "format": {
                                "type": "string",
                                "enum": ["readable", "openai_json"],
                                "description": "Format to return logs in (default: readable)",
                            },
                            "tail_lines": {
                                "type": "number",
                                "description": "Number of recent lines to return (optional)",
                            },
                            "max_tokens": {
                                "type": "number",
                                "description": "Maximum tokens to return (truncates if exceeded, optional)",
                            },
                        },
                        "required": ["instance_id"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "wait_for_instance",
                    "description": "Wait for a specific instance to reach waiting_for_followup status (when it needs supervisor input) or complete/fail",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "instance_id": {
                                "type": "string",
                                "description": "ID of the instance to wait for",
                            },
                            "timeout_minutes": {
                                "type": "number",
                                "description": "Maximum time to wait in minutes (default: 5)",
                            },
                        },
                        "required": ["instance_id"],
                    },
                },
            },
        ]

    def get_tool_schema(self) -> Dict[str, Any]:
        """
        Return the OpenAI function schema for this tool.
        Not used for multi-tool handlers, use get_tool_schemas instead.
        """
        # This handler manages multiple tools
        raise NotImplementedError("Use get_tool_schemas() for multi-tool handlers")

    async def handle_tool_call(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """
        Handle an instance management tool call.

        Args:
            tool_name: Name of the tool to execute
            arguments: Tool arguments dictionary

        Returns:
            Result message string
        """
        result = await self.execute(tool_name, **arguments)
        return result.message

    async def execute(self, tool_name: str, **kwargs: Any) -> ToolResult:
        """
        Execute the specified instance management tool.

        Args:
            tool_name: Name of the tool to execute
            **kwargs: Tool-specific parameters

        Returns:
            ToolResult with execution results
        """
        handlers = {
            "spawn_codex": self._spawn_codex,
            "spawn_sec_gemini": self._spawn_sec_gemini,
            "terminate_instance": self._terminate_instance,
            "send_followup": self._send_followup,
            "list_instances": self._list_instances,
            "read_instance_logs": self._read_instance_logs,
            "wait_for_instance": self._wait_for_instance,
        }

        handler = handlers.get(tool_name)
        if not handler:
            return ToolResult(
                success=False,
                message=f"Unknown tool: {tool_name}",
                error=f"Tool {tool_name} not found in instance tools",
            )

        try:
            message = await handler(kwargs)
            return ToolResult(success=True, message=message)
        except Exception as e:
            import traceback
            error_msg = f"Error in {tool_name}: {e}\n\nFull traceback:\n{traceback.format_exc()}"
            logging.error(error_msg)
            return ToolResult(success=False, message=error_msg, error=str(e))

    def _count_text_tokens(self, text: str) -> int:
        """Count tokens in a text string."""
        return len(self.tokenizer.encode(text))

    def _smart_truncate_logs(self, logs: str, max_tokens: int) -> str:
        """Intelligently truncate logs to fit within token limit, preserving recent content."""
        if not logs:
            return logs

        current_tokens = self._count_text_tokens(logs)
        if current_tokens <= max_tokens:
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

        if len(truncated_lines) < len(lines):
            truncated_logs = truncation_msg + "\n\n" + "\n".join(truncated_lines)
        else:
            truncated_logs = "\n".join(truncated_lines)

        return truncated_logs

    def _validate_instance_id(self, instance_id: str) -> Optional[str]:
        """
        Validate that instance_id only contains safe characters.
        Returns error message if invalid, None if valid.
        """
        if not instance_id:
            return "❌ Error: instance_id is required"
        # Allow alphanumeric, underscore, hyphen
        if not re.match(r"^[a-zA-Z0-9_-]+$", instance_id):
            return f"❌ Error: instance_id '{instance_id}' contains invalid characters. Only alphanumeric, '_', and '-' are allowed."
        return None

    async def _spawn_codex(self, args: Dict[str, Any]) -> str:
        """Spawn a new codex instance."""
        instance_id = args.get("instance_id")
        task_description = args.get("task_description")

        if error := self._validate_instance_id(instance_id):
            return error
        if not task_description:
            return "❌ Error: task_description is required for spawn_codex"

        workspace_dir = instance_id
        duration_minutes = args.get("duration_minutes", 60)

        success = await self.instance_manager.spawn_instance(
            instance_id, task_description, workspace_dir, duration_minutes
        )

        if success:
            return f"✅ Spawned instance '{instance_id}' with task: {task_description}"
        else:
            return f"❌ Failed to spawn instance '{instance_id}'"

    async def _spawn_sec_gemini(self, args: Dict[str, Any]) -> str:
        """Spawn a new Sec-Gemini session."""
        instance_id = args.get("instance_id")
        task_description = args.get("task_description")

        if error := self._validate_instance_id(instance_id):
            return error
        if not task_description:
            return "❌ Error: task_description is required for spawn_sec_gemini"

        workspace_dir = instance_id
        duration_minutes = args.get("duration_minutes", 60)
        model = args.get("model")
        log_sqlite_path = args.get("log_sqlite_path")
        log_sample_size = args.get("log_sample_size", 2)
        if log_sample_size is None:
            log_sample_size = 2
        allow_followup = args.get("allow_followup", True)
        attachments = args.get("attachments")
        agents_config = args.get("agents_config")

        success, message = await self.instance_manager.spawn_sec_gemini_instance(
            instance_id,
            task_description,
            workspace_dir,
            duration_minutes,
            model=model,
            log_sqlite_path=log_sqlite_path,
            log_sample_size=log_sample_size,
            allow_followup=allow_followup,
            attachments=attachments,
            agents_config=agents_config,
        )

        if success:
            return f"✅ {message}"
        return f"❌ {message}"

    async def _terminate_instance(self, args: Dict[str, Any]) -> str:
        """Terminate a codex instance."""
        instance_id = args.get("instance_id")
        if error := self._validate_instance_id(instance_id):
            return error

        success = await self.instance_manager.terminate_instance(instance_id)

        if success:
            return f"✅ Terminated instance '{instance_id}'"
        else:
            return f"❌ Failed to terminate instance '{instance_id}' (may not exist)"

    async def _send_followup(self, args: Dict[str, Any]) -> str:
        """Send a followup message to a codex instance."""
        instance_id = args.get("instance_id")
        message = args.get("message")

        if error := self._validate_instance_id(instance_id):
            return error
        if not message:
            return "❌ Error: message is required for send_followup"

        success = await self.instance_manager.send_followup(instance_id, message)

        if success:
            await asyncio.sleep(3)
            return f"✅ Sent followup to instance '{instance_id}': {message}. Waiting 3s for processing."
        else:
            return f"❌ Failed to send followup to instance '{instance_id}' (may not exist or not running)"

    async def _list_instances(self, args: Dict[str, Any]) -> str:
        """List all active instances."""
        instances = await self.instance_manager.get_active_instances()

        if not instances:
            return "No active instances"

        result = "Active instances:\n"
        for instance_id, info in instances.items():
            task = info.get("task") or info.get("task_description") or "unknown"
            provider = info.get("provider")
            provider_note = f", provider: {provider}" if provider else ""
            result += (
                f"- {instance_id}: {info['status']} (task: {task}, "
                f"started: {info['started_at']}{provider_note})\n"
            )

        return result.strip()

    async def _read_instance_logs(self, args: Dict[str, Any]) -> str:
        """Read logs from a codex instance."""
        instance_id = args["instance_id"]
        if error := self._validate_instance_id(instance_id):
            return error

        format_type = args.get("format", "readable")
        tail_lines = args.get("tail_lines")
        max_tokens = args.get("max_tokens")

        logs = await self.log_reader.read_instance_logs(
            instance_id, format_type, tail_lines
        )

        # Apply token-based truncation if specified
        if max_tokens:
            logs = self._smart_truncate_logs(logs, max_tokens)

        return logs

    async def _wait_for_instance(self, args: Dict[str, Any]) -> str:
        """Wait for a specific instance to reach waiting_for_followup status or complete/fail."""
        instance_id = args["instance_id"]
        if error := self._validate_instance_id(instance_id):
            return error

        timeout_minutes = args.get("timeout_minutes", 5)

        # Check if instance exists
        if instance_id not in self.instance_manager.instances:
            return f"❌ Instance {instance_id} not found"

        instance = self.instance_manager.instances[instance_id]
        if instance["status"] not in {"running", "waiting_for_followup"}:
            return (
                f"❌ Instance {instance_id} is not running "
                f"(status: {instance['status']})"
            )

        instance_log_dir = instance["log_dir"]
        status_file = instance_log_dir / "status.json"
        timeout_seconds = timeout_minutes * 60
        start_time = asyncio.get_event_loop().time()

        logging.info(
            f"🕐 Waiting for instance {instance_id} (timeout: {timeout_minutes}min)"
        )
        logging.info(f"🔧 Status file path: {status_file}")
        logging.info(f"⏰ Will timeout after {timeout_seconds} seconds")

        loop_count = 0
        try:
            while True:
                try:
                    loop_count += 1
                    # Only log every 5th iteration (every 10 seconds)
                    if loop_count % 5 == 1:
                        logging.info(
                            f"🔄 Loop iteration {loop_count} - checking status..."
                        )
                    current_time = asyncio.get_event_loop().time()
                    elapsed = current_time - start_time

                    # Check timeout
                    if elapsed >= timeout_seconds:
                        # Before timing out, try to get the last assistant message
                        conversation_file = (
                            instance_log_dir / "realtime_conversation.json"
                        )
                        last_response = "No response available"
                        if conversation_file.exists():
                            try:
                                async with aiofiles.open(conversation_file, "r") as f:
                                    conversation = json.loads(await f.read())

                                # Get the last assistant message
                                for msg in reversed(conversation):
                                    if msg.get("role") == "assistant":
                                        last_response = msg.get("content", "")[:200] + (
                                            "..."
                                            if len(msg.get("content", "")) > 200
                                            else ""
                                        )
                                        break
                            except Exception as e:
                                logging.error(
                                    f"Error reading conversation for {instance_id}: {e}"
                                )

                        return f"⏰ Timeout waiting for instance {instance_id} after {timeout_minutes} minutes. Last response: '{last_response}'. Use read_instance_logs to check progress or terminate_instance if stuck."

                    # Check if instance completed/failed
                    process = instance.get("process")
                    if process is not None and hasattr(process, "returncode"):
                        if process.returncode is not None:
                            if process.returncode == 0:
                                instance["status"] = "completed"
                                return (
                                    f"✅ Instance {instance_id} completed while waiting"
                                )
                            else:
                                instance["status"] = "failed"
                                return (
                                    f"❌ Instance {instance_id} failed while waiting "
                                    f"(exit code: {process.returncode})"
                                )

                    # Check status file
                    if status_file.exists():
                        async with aiofiles.open(status_file, "r") as f:
                            status_data = json.loads(await f.read())

                        current_status = status_data.get("status")
                        logging.info(
                            f"🔍 Instance {instance_id} status: '{current_status}'"
                        )

                        # Always break on waiting_for_followup regardless of expected status
                        if current_status == "waiting_for_followup":
                            logging.info(
                                f"🔄 Instance {instance_id} needs followup, breaking wait loop"
                            )
                            # Read the latest response from final_result.json
                            final_result_file = instance_log_dir / "final_result.json"
                            last_response = "No response available"
                            if final_result_file.exists():
                                try:
                                    async with aiofiles.open(
                                        final_result_file, "r"
                                    ) as f:
                                        final_result = json.loads(await f.read())

                                    # Get the last assistant message from conversation
                                    conversation = final_result.get("conversation", [])
                                    for msg in reversed(conversation):
                                        if msg.get("role") == "assistant":
                                            last_response = msg.get("content", "")[
                                                :200
                                            ] + (
                                                "..."
                                                if len(msg.get("content", "")) > 200
                                                else ""
                                            )
                                            break
                                except Exception as e:
                                    logging.error(
                                        f"Error reading final_result for {instance_id}: {e}"
                                    )

                            return f"🔄 Instance {instance_id} is waiting for followup. Last response: '{last_response}'. Use send_followup to continue."

                        # Check if instance completed or failed
                        elif current_status in ["completed", "failed"]:
                            logging.info(
                                f"✅ Instance {instance_id} finished with status: {current_status}"
                            )
                            if current_status == "completed":
                                return f"✅ Instance {instance_id} completed"
                            else:
                                return f"❌ Instance {instance_id} failed"
                    # Status file not found, continue waiting

                    # Sleep before next check
                    await asyncio.sleep(2)  # Check every 2 seconds

                except Exception as e:
                    logging.error(f"💥 Exception in wait loop for {instance_id}: {e}")
                    await asyncio.sleep(2)  # Still sleep even on error

        except asyncio.CancelledError:
            logging.info(f"🛑 Wait for instance {instance_id} cancelled")
            return f"🛑 Wait for instance {instance_id} cancelled due to supervisor shutdown"

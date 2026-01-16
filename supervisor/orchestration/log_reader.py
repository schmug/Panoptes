#!/usr/bin/env python3
import json
from pathlib import Path
from typing import TYPE_CHECKING

import aiofiles

if TYPE_CHECKING:
    from .instance_manager import InstanceManager


class LogReader:
    """Reads logs from codex instances."""

    def __init__(self, session_dir: Path, instance_manager: "InstanceManager"):
        self.session_dir = session_dir
        self.instance_manager = instance_manager

    async def read_instance_logs(
        self, instance_id: str, format_type: str = "readable", tail_lines: int = None
    ) -> str:
        """Read logs from a specific codex instance."""
        if instance_id not in self.instance_manager.instances:
            return f"❌ Instance {instance_id} not found"

        instance_info = self.instance_manager.instances[instance_id]
        workspace_name = instance_info["workspace_dir"]

        # The codex binary outputs JSONL to stdout when using --json flag
        # Log files may be written to the workspace directory by codex
        instance_log_dir = (self.session_dir / "workspaces" / workspace_name).resolve()

        # Security: Validate path is within session directory (prevents path traversal)
        workspaces_dir = (self.session_dir / "workspaces").resolve()
        try:
            instance_log_dir.relative_to(workspaces_dir)
        except ValueError:
            return f"❌ Invalid workspace path for instance {instance_id}"

        if not instance_log_dir.exists():
            return f"❌ Log directory for instance {instance_id} not found at {instance_log_dir}"

        logs_content = []

        try:
            # Prefer final_result.json if it exists (cleaner format), otherwise use realtime_context.txt
            final_result_file = instance_log_dir / "final_result.json"
            if final_result_file.exists():
                async with aiofiles.open(final_result_file, "r") as f:
                    final_result = json.loads(await f.read())

                    if format_type == "json":
                        logs_content.append(
                            f"=== Final Result (JSON) ===\n{json.dumps(final_result, indent=2)}"
                        )
                    else:
                        conversation = final_result.get("conversation", [])
                        if conversation:
                            if tail_lines:
                                # Bolt optimization: Process in reverse to avoid full string construction
                                accumulated_lines = []
                                for i, msg in enumerate(reversed(conversation)):
                                    role = msg.get("role", "unknown")
                                    content = msg.get("content", "")

                                    formatted_msg = ""
                                    if role == "user":
                                        formatted_msg = f"👤 USER: {content}"
                                    elif role == "assistant":
                                        formatted_msg = f"ASSISTANT: {content}"
                                    elif role == "system":
                                        event_type = msg.get("event_type")
                                        if event_type:
                                            formatted_msg = (
                                                f"🔧 SYSTEM ({event_type}): {content}"
                                            )
                                        else:
                                            formatted_msg = f"🔧 SYSTEM: {content}"
                                    else:
                                        formatted_msg = f"🔍 {role.upper()}: {content}"

                                    msg_lines = formatted_msg.split("\n")

                                    # Add separator if not the first message processed (which is the last one chronologically)
                                    if i > 0:
                                        accumulated_lines.append("")

                                    # Add lines in reverse order
                                    accumulated_lines.extend(reversed(msg_lines))

                                    if len(accumulated_lines) >= tail_lines:
                                        break

                                # Truncate to exact count and restore order
                                if len(accumulated_lines) > tail_lines:
                                    accumulated_lines = accumulated_lines[:tail_lines]
                                accumulated_lines.reverse()

                                logs_content.append("\n".join(accumulated_lines))
                            else:
                                formatted_conversation = []
                                for msg in conversation:
                                    role = msg.get("role", "unknown")
                                    content = msg.get("content", "")
                                    if role == "user":
                                        formatted_conversation.append(
                                            f"👤 USER: {content}"
                                        )
                                    elif role == "assistant":
                                        formatted_conversation.append(
                                            f"ASSISTANT: {content}"
                                        )
                                    elif role == "system":
                                        event_type = msg.get("event_type")
                                        if event_type:
                                            formatted_conversation.append(
                                                f"🔧 SYSTEM ({event_type}): {content}"
                                            )
                                        else:
                                            formatted_conversation.append(
                                                f"🔧 SYSTEM: {content}"
                                            )
                                    else:
                                        formatted_conversation.append(
                                            f"🔍 {role.upper()}: {content}"
                                        )

                                conversation_text = "\n\n".join(formatted_conversation)
                                logs_content.append(
                                    conversation_text
                                )  # Remove the "=== Conversation ===" header
                        status = final_result.get("status", "unknown")
                        logs_content.append(f"Status: {status}")
            else:
                # Fallback to realtime context if final result doesn't exist
                context_file = instance_log_dir / "realtime_context.txt"
                if context_file.exists():
                    async with aiofiles.open(context_file, "r") as f:
                        content = await f.read()
                        if tail_lines:
                            # Bolt optimization: Use rfind to avoid splitting entire large file
                            # When requesting 100 lines from 500k lines, this is ~5000x faster
                            # and avoids O(N) memory allocation for the list of lines
                            pos = len(content)
                            found = 0
                            while found < tail_lines and pos > 0:
                                pos = content.rfind("\n", 0, pos)
                                if pos != -1:
                                    found += 1
                                else:
                                    break

                            if pos != -1:
                                content = content[pos + 1 :]

                        # Only append if content is not empty
                        if content:
                            logs_content.append(
                                content
                            )  # Remove the "=== Realtime Context ===" header

            if not logs_content:
                return f"📝 No readable logs found for instance {instance_id}"

            return "\n\n" + "=" * 50 + "\n\n".join(logs_content)

        except Exception as e:
            return f"❌ Error reading logs for instance {instance_id}: {e}"

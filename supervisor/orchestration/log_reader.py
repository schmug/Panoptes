#!/usr/bin/env python3
import json
import os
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

    async def _read_last_lines_efficient(self, filepath: Path, line_count: int) -> str:
        """Efficiently read the last N lines of a file without loading it all."""
        if not filepath.exists():
            return ""

        # Default chunk size for reading backwards (16KB)
        chunk_size = 16384

        async with aiofiles.open(filepath, "rb") as f:
            # Move to end of file
            await f.seek(0, os.SEEK_END)
            file_size = await f.tell()

            if file_size == 0:
                return ""

            remaining_bytes = file_size
            lines_found = 0
            blocks = []

            while remaining_bytes > 0 and lines_found <= line_count:
                # Calculate position to read from
                read_size = min(chunk_size, remaining_bytes)
                seek_pos = remaining_bytes - read_size

                await f.seek(seek_pos)
                chunk = await f.read(read_size)

                # Count newlines in this chunk
                # We simply count \n characters
                num_newlines = chunk.count(b'\n')
                lines_found += num_newlines

                blocks.append(chunk)
                remaining_bytes -= read_size

        # Reconstruct content from blocks (they are in reverse order)
        # Combine all blocks
        content_bytes = b"".join(reversed(blocks))

        # Decode
        content = content_bytes.decode('utf-8', errors='replace')

        if not content:
            return ""

        # If we read more lines than needed, trim from start
        # Use efficient rfind loop similar to previous optimization but on the smaller content
        pos = len(content)
        found = 0

        # If content ends with newline, the last split element is empty,
        # but typically lines are defined by separators.
        # We need `line_count` lines.

        # Use existing reliable rfind strategy on the partial content
        while found < line_count and pos > 0:
            pos = content.rfind("\n", 0, pos)
            if pos != -1:
                found += 1
            else:
                break

        if pos != -1:
            # We found the start of the Nth line from end
            return content[pos + 1:]

        return content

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
                            formatted_conversation = []
                            for msg in conversation:
                                role = msg.get("role", "unknown")
                                content = msg.get("content", "")
                                if role == "user":
                                    formatted_conversation.append(f"👤 USER: {content}")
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
                            if tail_lines:
                                lines = conversation_text.split("\n")
                                conversation_text = "\n".join(lines[-tail_lines:])
                            logs_content.append(
                                conversation_text
                            )  # Remove the "=== Conversation ===" header
                        status = final_result.get("status", "unknown")
                        logs_content.append(f"Status: {status}")
            else:
                # Fallback to realtime context if final result doesn't exist
                context_file = instance_log_dir / "realtime_context.txt"
                if context_file.exists():
                    if tail_lines:
                        # Bolt optimization: Read backwards from file
                        content = await self._read_last_lines_efficient(context_file, tail_lines)
                    else:
                        async with aiofiles.open(context_file, "r") as f:
                            content = await f.read()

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

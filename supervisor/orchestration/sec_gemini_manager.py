#!/usr/bin/env python3
import asyncio
import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import aiofiles

from ..prompts.sec_gemini_prompt import get_sec_gemini_prompt


def _is_truthy(value: Optional[str]) -> bool:
    if value is None:
        return False
    return value.strip().lower() in {"1", "true", "yes", "on"}


class SecGeminiInstanceManager:
    """Manages Sec-Gemini sessions spawned by the supervisor."""

    def __init__(
        self,
        session_dir: Path,
        api_key: Optional[str] = None,
        enabled: Optional[bool] = None,
        base_url: Optional[str] = None,
        base_websockets_url: Optional[str] = None,
        default_model: Optional[str] = None,
    ):
        self.session_dir = session_dir
        self.api_key = api_key or os.getenv("SEC_GEMINI_API_KEY")
        self.enabled = (
            enabled
            if enabled is not None
            else _is_truthy(os.getenv("SEC_GEMINI_ENABLED"))
        )
        self.base_url = base_url or os.getenv("SEC_GEMINI_BASE_URL")
        self.base_websockets_url = base_websockets_url or os.getenv(
            "SEC_GEMINI_WEBSOCKETS_URL"
        )
        self.default_model = default_model or os.getenv(
            "SEC_GEMINI_MODEL", "sec-gemini-v1"
        )
        self.instances: Dict[str, Dict[str, Any]] = {}
        self._status_lock = asyncio.Lock()
        self._log_lock = asyncio.Lock()

    def _load_sdk(self):
        try:
            from sec_gemini import SecGemini

            return SecGemini
        except (ImportError, ModuleNotFoundError, AttributeError) as exc:
            logging.error(f"❌ Sec-Gemini SDK not available: {exc}")
            return None

    def _load_log_store(self):
        try:
            from sec_gemini.logs_reasoning.sqlite_backend.sqlite import SQLiteStore

            return SQLiteStore
        except (ImportError, ModuleNotFoundError, AttributeError) as exc:
            logging.error(f"❌ Sec-Gemini log reasoning modules not available: {exc}")
            return None

    def _ensure_workspace(self, workspace_dir: str) -> Path:
        workspace_name = Path(workspace_dir).name
        workspace_path = self.session_dir / "workspaces" / workspace_name
        if not self.session_dir.is_absolute():
            self.session_dir = self.session_dir.resolve()
            workspace_path = self.session_dir / "workspaces" / workspace_name
        workspace_path.mkdir(parents=True, exist_ok=True)
        return workspace_path

    async def spawn_instance(
        self,
        instance_id: str,
        task_description: str,
        workspace_dir: str,
        duration_minutes: int,
        model: Optional[str] = None,
        log_sqlite_path: Optional[str] = None,
        log_sample_size: int = 2,
        allow_followup: bool = True,
        attachments: Optional[list[str]] = None,
        agents_config: Optional[Dict[str, Any]] = None,
    ) -> Tuple[bool, str]:
        """Spawn a new Sec-Gemini session and run the initial query."""
        if instance_id in self.instances:
            return False, f"Instance {instance_id} already exists"

        if not self.enabled:
            return (
                False,
                "Sec-Gemini is disabled. Set SEC_GEMINI_ENABLED=true to enable.",
            )

        if not self.api_key:
            return (
                False,
                "SEC_GEMINI_API_KEY is not set. Provide a Sec-Gemini API key.",
            )

        SecGemini = self._load_sdk()
        if not SecGemini:
            return (
                False,
                "Sec-Gemini SDK not installed. Install the sec-gemini package.",
            )

        workspace_path = self._ensure_workspace(workspace_dir)
        model_to_use = model or self.default_model

        tools = None
        has_log_tools = False
        if log_sqlite_path:
            log_path = Path(log_sqlite_path)
            if not log_path.exists():
                return False, f"Log SQLite file not found: {log_path}"

            SQLiteStore = self._load_log_store()
            if not SQLiteStore:
                return (
                    False,
                    "Sec-Gemini log reasoning modules unavailable in this environment.",
                )
            logstore = SQLiteStore(str(log_path), n_records_to_sample=log_sample_size)
            tools = logstore.make_tools()
            has_log_tools = True

        client_kwargs = {"api_key": self.api_key}
        if self.base_url:
            client_kwargs["base_url"] = self.base_url
        if self.base_websockets_url:
            client_kwargs["base_websockets_url"] = self.base_websockets_url

        sec_gem = SecGemini(**client_kwargs)

        enable_logging = True
        try:
            ui = sec_gem.get_user_info()
            if getattr(getattr(ui, "user", None), "never_log", False):
                enable_logging = False
        except (RuntimeError, ValueError, AttributeError):
            pass

        ttl_seconds = max(int(duration_minutes) * 60, 60)
        session_kwargs = {
            "name": f"sec-gemini-{instance_id}",
            "description": task_description[:200],
            "ttl": ttl_seconds,
            "tools": tools,
            "model": model_to_use,
            "enable_logging": enable_logging,
            "agents_config": agents_config,
        }
        session_kwargs = {k: v for k, v in session_kwargs.items() if v is not None}

        try:
            session = sec_gem.create_session(**session_kwargs)
        except TypeError:
            fallback_kwargs = {
                "tools": tools,
                "model": model_to_use,
                "enable_logging": enable_logging,
                "agents_config": agents_config,
            }
            fallback_kwargs = {
                k: v for k, v in fallback_kwargs.items() if v is not None
            }
            session = sec_gem.create_session(**fallback_kwargs)

        if attachments:
            await self._attach_files(session, attachments)

        self.instances[instance_id] = {
            "provider": "sec_gemini",
            "session": session,
            "task": task_description,
            "workspace_dir": workspace_path.name,
            "started_at": datetime.now(timezone.utc).isoformat(),
            "duration_minutes": duration_minutes,
            "log_dir": workspace_path.resolve(),
            "status": "running",
            "model": model_to_use,
            "has_log_tools": has_log_tools,
            "allow_followup": allow_followup,
            "in_progress": False,
            "conversation": [],
        }

        await self._write_status(instance_id, "running")

        self._start_stream(instance_id, task_description)
        logging.info(f"🚀 Spawned Sec-Gemini instance {instance_id}")
        return True, f"Spawned Sec-Gemini instance {instance_id}"

    async def terminate_instance(self, instance_id: str) -> bool:
        """Terminate a Sec-Gemini session."""
        if instance_id not in self.instances:
            return False

        instance = self.instances[instance_id]
        task_handle = instance.get("task_handle")
        if task_handle and not task_handle.done():
            task_handle.cancel()
            try:
                await task_handle
            except asyncio.CancelledError:
                pass

        session = instance.get("session")
        if session and hasattr(session, "close"):
            try:
                session.close()
            except (RuntimeError, OSError):
                pass

        instance["status"] = "terminated"
        await self._write_status(instance_id, "terminated")
        logging.info(f"✅ Terminated Sec-Gemini instance {instance_id}")
        return True

    async def send_followup(self, instance_id: str, message: str) -> bool:
        """Send a followup message to an existing Sec-Gemini session."""
        if instance_id not in self.instances:
            return False

        instance = self.instances[instance_id]
        if instance.get("in_progress"):
            return False

        if not instance.get("allow_followup", True):
            return False

        if instance.get("status") in {"terminated", "failed", "timeout"}:
            return False

        self._start_stream(instance_id, message, is_followup=True)
        return True

    async def get_active_instances(self) -> Dict[str, Dict[str, Any]]:
        """Get all Sec-Gemini instances with their status."""
        active = {}
        async with self._status_lock:
            for instance_id, info in self.instances.items():
                if info["status"] in {"terminated"}:
                    continue

                active[instance_id] = {
                    "instance_id": instance_id,
                    "task_description": info["task"],
                    "started_at": info["started_at"],
                    "status": info["status"],
                    "workspace_dir": info["workspace_dir"],
                    "duration_minutes": info.get("duration_minutes", 60),
                    "provider": "sec_gemini",
                    "model": info.get("model"),
                }
        return active

    async def check_for_responses(self) -> Dict[str, str]:
        """Check all Sec-Gemini instances for responses waiting for followup."""
        responses = {}
        for instance_id, instance in self.instances.items():
            if instance.get("status") not in {"running", "waiting_for_followup"}:
                continue

            instance_log_dir = instance["log_dir"]
            status_file = instance_log_dir / "status.json"
            try:
                if not status_file.exists():
                    continue

                async with aiofiles.open(status_file, "r") as f:
                    status_data = json.loads(await f.read())

                if status_data.get("status") != "waiting_for_followup":
                    continue

                final_result_file = instance_log_dir / "final_result.json"
                if not final_result_file.exists():
                    continue

                async with aiofiles.open(final_result_file, "r") as f:
                    final_result = json.loads(await f.read())

                conversation = final_result.get("conversation", [])
                for msg in reversed(conversation):
                    if msg.get("role") == "assistant":
                        responses[instance_id] = msg.get("content", "")
                        break
            except (OSError, json.JSONDecodeError, KeyError) as exc:
                logging.error(
                    f"Error checking Sec-Gemini response for {instance_id}: {exc}"
                )

        return responses

    def _start_stream(self, instance_id: str, prompt: str, is_followup: bool = False):
        instance = self.instances[instance_id]
        instance["in_progress"] = True
        task = asyncio.create_task(self._run_stream(instance_id, prompt, is_followup))
        instance["task_handle"] = task

    async def _attach_files(self, session, attachments: list[str]) -> None:
        for attachment in attachments:
            attachment_path = Path(attachment)
            if not attachment_path.exists():
                logging.warning(
                    f"⚠️  Attachment not found for Sec-Gemini: {attachment_path}"
                )
                continue

            if hasattr(session, "attach_file_from_disk"):
                try:
                    session.attach_file_from_disk(str(attachment_path))
                    logging.info(
                        f"📎 Attached file to Sec-Gemini session: {attachment_path}"
                    )
                except (OSError, RuntimeError, ValueError) as exc:
                    logging.error(f"❌ Failed to attach file {attachment_path}: {exc}")
            else:
                logging.warning("⚠️  Sec-Gemini session does not support attachments")
                break

    async def _run_stream(self, instance_id: str, prompt: str, is_followup: bool):
        instance = self.instances[instance_id]
        session = instance["session"]
        log_dir = instance["log_dir"]
        allow_followup = instance.get("allow_followup", True)

        rendered_prompt = (
            prompt
            if is_followup
            else get_sec_gemini_prompt(prompt, bool(instance.get("has_log_tools")))
        )

        conversation = instance.get("conversation", [])
        if not is_followup:
            conversation.append(
                {"role": "system", "content": "Sec-Gemini session initialized."}
            )
        conversation.append({"role": "user", "content": rendered_prompt})
        await self._write_realtime_conversation(log_dir, conversation)

        realtime_context = log_dir / "realtime_context.txt"
        events_file = log_dir / "sec_gemini_events.jsonl"

        status = "running"
        error_message = None
        try:
            timeout_seconds = max(int(instance.get("duration_minutes", 60)) * 60, 60)
            if not hasattr(session, "stream"):
                if hasattr(session, "query"):
                    response = session.query(rendered_prompt)
                else:
                    response = "Sec-Gemini session returned no stream or query method."
                message_entry = self._format_message(response)
                conversation.append(
                    {
                        "role": "assistant",
                        "content": message_entry["formatted"],
                        "message_type": message_entry["message_type"],
                        "title": message_entry["title"],
                    }
                )
                await self._append_text(realtime_context, message_entry["formatted"])
                await self._append_event(events_file, message_entry)
                await self._write_realtime_conversation(log_dir, conversation)
            else:
                async with asyncio.timeout(timeout_seconds):
                    async for message in session.stream(rendered_prompt):
                        message_entry = self._format_message(message)

                        conversation.append(
                            {
                                "role": "assistant",
                                "content": message_entry["formatted"],
                                "message_type": message_entry["message_type"],
                                "title": message_entry["title"],
                            }
                        )

                        await self._append_text(
                            realtime_context, message_entry["formatted"]
                        )
                        await self._append_event(events_file, message_entry)
                        await self._write_realtime_conversation(log_dir, conversation)

            status = "waiting_for_followup" if allow_followup else "completed"
        except asyncio.TimeoutError:
            status = "timeout"
            error_message = "Sec-Gemini stream timed out."
            logging.warning(f"⏰ Sec-Gemini instance {instance_id} timed out")
        except (RuntimeError, ValueError, OSError, AttributeError) as exc:
            status = "failed"
            error_message = str(exc)
            logging.error(f"❌ Sec-Gemini instance {instance_id} failed: {exc}")
        finally:
            instance["status"] = status
            instance["in_progress"] = False
            instance["conversation"] = conversation
            await self._write_status(instance_id, status, error_message)
            await self._write_final_result(
                instance_id, status, conversation, error_message
            )

    def _format_message(self, message: Any) -> Dict[str, Any]:
        if isinstance(message, str):
            msg_type_value = "RESULT"
            title = ""
            content = message
        else:
            msg_type = getattr(message, "message_type", None)
            msg_type_value = getattr(msg_type, "value", msg_type)
            msg_type_value = str(msg_type_value or "INFO").upper()

            title = getattr(message, "title", "") or ""
            content = getattr(message, "content", "") or ""
            if not content:
                content = str(message)
        if not isinstance(title, str):
            title = str(title)
        if not isinstance(content, str):
            content = str(content)

        header = f"[{msg_type_value}]"
        if title:
            header = f"{header} {title.strip()}"

        formatted = header
        if content:
            formatted = f"{header}\n{content}"

        formatted = formatted.rstrip() + "\n\n"

        return {
            "message_type": msg_type_value,
            "title": title.strip(),
            "content": content,
            "formatted": formatted,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    async def _append_text(self, path: Path, content: str) -> None:
        async with self._log_lock:
            async with aiofiles.open(path, "a") as f:
                await f.write(content)

    async def _append_event(self, path: Path, payload: Dict[str, Any]) -> None:
        async with self._log_lock:
            async with aiofiles.open(path, "a") as f:
                await f.write(json.dumps(payload) + "\n")

    async def _write_realtime_conversation(
        self, log_dir: Path, conversation: list[Dict[str, Any]]
    ) -> None:
        conversation_file = log_dir / "realtime_conversation.json"
        async with self._log_lock:
            async with aiofiles.open(conversation_file, "w") as f:
                await f.write(json.dumps(conversation, indent=2))

    async def _write_status(
        self, instance_id: str, status: str, error: Optional[str] = None
    ) -> None:
        instance = self.instances[instance_id]
        status_file = instance["log_dir"] / "status.json"
        payload = {
            "status": status,
            "provider": "sec_gemini",
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        if error:
            payload["error"] = error
        async with self._status_lock:
            async with aiofiles.open(status_file, "w") as f:
                await f.write(json.dumps(payload, indent=2))

    async def _write_final_result(
        self,
        instance_id: str,
        status: str,
        conversation: list[Dict[str, Any]],
        error: Optional[str] = None,
    ) -> None:
        instance = self.instances[instance_id]
        payload = {
            "status": status,
            "provider": "sec_gemini",
            "model": instance.get("model"),
            "task": instance.get("task"),
            "conversation": conversation,
        }
        if error:
            payload["error"] = error
        final_result_file = instance["log_dir"] / "final_result.json"
        async with self._status_lock:
            async with aiofiles.open(final_result_file, "w") as f:
                await f.write(json.dumps(payload, indent=2))

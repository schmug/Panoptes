#!/usr/bin/env python3
import asyncio
import json
import logging
import os
import signal
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Optional, List

import aiofiles
from .router import TaskRouter
from .prompt_generator import PromptGenerator


class InstanceManager:
    """Manages codex instances spawned by the supervisor."""

    def __init__(
        self,
        session_dir: Path,
        codex_binary: str,
        use_prompt_generation: bool = False,
        api_key: Optional[str] = None,
        use_openrouter: bool = False,
        llm_provider: Optional[str] = None,
        llm_base_url: Optional[str] = None,
        subagent_model: Optional[str] = None,
        subagent_provider: Optional[str] = None,
        subagent_api_key: Optional[str] = None,
        subagent_base_url: Optional[str] = None,
        sec_gemini_enabled: Optional[bool] = None,
        router_model: Optional[str] = None,
    ):
        self.session_dir: Path = session_dir
        # Resolve codex_binary to absolute path to avoid issues when subprocess cwd changes
        self.codex_binary: str = str(Path(codex_binary).resolve())
        self.use_prompt_generation: bool = use_prompt_generation
        self.api_key: Optional[str] = api_key
        self.use_openrouter: bool = use_openrouter
        self.llm_provider: Optional[str] = llm_provider
        self.llm_base_url: Optional[str] = llm_base_url
        self.subagent_model: Optional[str] = subagent_model
        self.subagent_provider: Optional[str] = subagent_provider
        self.subagent_api_key: Optional[str] = subagent_api_key
        self.subagent_base_url: Optional[str] = subagent_base_url
        self.sec_gemini_enabled: Optional[bool] = sec_gemini_enabled
        self.instances: Dict[str, Dict[str, Any]] = {}
        # Lock for protecting instance status modifications
        self._status_lock: asyncio.Lock = asyncio.Lock()

        # Initialize router and prompt generator with API credentials
        self.router: TaskRouter = TaskRouter(
            api_key=api_key,
            use_openrouter=use_openrouter,
            provider=llm_provider,
            base_url=llm_base_url,
            sec_gemini_enabled=sec_gemini_enabled,
            router_model=router_model,
        )
        self.prompt_generator: Optional[PromptGenerator] = (
            PromptGenerator(
                api_key=api_key,
                use_openrouter=use_openrouter,
                provider=llm_provider,
                base_url=llm_base_url,
            )
            if use_prompt_generation
            else None
        )

    def _format_provider_override(
        self, provider_id: str, name: str, base_url: str, env_key: Optional[str]
    ) -> List[str]:
        parts = [
            f'name = "{name}"',
            f'base_url = "{base_url}"',
            'wire_api = "chat"',
        ]
        if env_key:
            parts.append(f'env_key = "{env_key}"')
        table = "{ " + ", ".join(parts) + " }"
        return [
            "-c",
            f"model_providers.{provider_id}={table}",
            "-c",
            f'model_provider="{provider_id}"',
        ]

    async def spawn_instance(
        self,
        instance_id: str,
        task_description: str,
        workspace_dir: str,
        duration_minutes: int,
        specialist: str = "generalist",
    ) -> bool:
        """Spawn a new codex instance."""
        if instance_id in self.instances:
            logging.warning(f"Instance {instance_id} already exists")
            return False

        workspace_name: str = Path(workspace_dir).name
        workspace_path: Path = self.session_dir / "workspaces" / workspace_name
        if not self.session_dir.is_absolute():
            self.session_dir = self.session_dir.resolve()
            workspace_path = self.session_dir / "workspaces" / workspace_name

        workspace_path.mkdir(parents=True, exist_ok=True)

        # Determine if we should use prompt generation or routing
        custom_prompt_file: Optional[Path] = None
        if self.use_prompt_generation and self.prompt_generator:
            # Generate custom system prompt
            success: bool
            custom_prompt: str
            success, custom_prompt = await self.prompt_generator.generate_system_prompt(
                task_description
            )
            if success:
                # Write custom prompt to temporary file
                custom_prompt_file = workspace_path / f"custom_prompt_{instance_id}.md"
                try:
                    with open(custom_prompt_file, "w", encoding="utf-8") as f:
                        f.write(custom_prompt)
                    logging.info(
                        f"✅ Generated custom prompt for instance {instance_id}"
                    )
                except Exception as e:
                    logging.error(f"❌ Failed to write custom prompt file: {e}")
                    custom_prompt_file = None
            else:
                logging.warning(
                    f"⚠️  Custom prompt generation failed for {instance_id}, falling back to routing"
                )

        # If prompt generation failed or not enabled, use routing to select specialist
        if not custom_prompt_file:
            # Use router to determine specialist if not already provided
            if specialist == "generalist":
                try:
                    routing_result: Dict[str, Any] = await self.router.route_task(task_description)
                    specialist = routing_result["specialist"]
                    logging.info(f"🧭 Router selected specialist: {specialist}")
                except Exception as e:
                    logging.error(f"❌ Routing failed: {e}, using generalist")
                    specialist = "generalist"

        # Use absolute paths to avoid relative path issues that cause nested directory creation
        abs_workspace_path: Path = workspace_path.resolve()

        # Build command with only supported codex CLI arguments
        # Supported: --dangerously-bypass-approvals-and-sandbox, --skip-git-repo-check,
        #            -C <dir>, -m <model>, -c <key=value>, --json, -o <file>
        cmd: List[str] = [
            self.codex_binary,
            "exec",
            "--dangerously-bypass-approvals-and-sandbox",
            "--skip-git-repo-check",
            "-C",
            str(abs_workspace_path),
            "--json",  # Output as JSONL for easier parsing
        ]

        env: Dict[str, str] = os.environ.copy()

        # Pass API key to codex subprocess (subagent provider config)
        provider: str = (
            (self.subagent_provider or os.getenv("SUBAGENT_PROVIDER") or "")
            .strip()
            .lower()
        )
        subagent_key: Optional[str] = self.subagent_api_key or self.api_key
        subagent_model: Optional[str] = self.subagent_model or os.getenv("SUBAGENT_MODEL")
        subagent_base_url: Optional[str] = self.subagent_base_url

        if provider == "openrouter":
            if subagent_key:
                env["OPENROUTER_API_KEY"] = subagent_key
            cmd.extend(
                self._format_provider_override(
                    "openrouter",
                    "OpenRouter",
                    "https://openrouter.ai/api/v1",
                    "OPENROUTER_API_KEY" if subagent_key else None,
                )
            )
        elif provider == "litellm":
            litellm_base_url: str = subagent_base_url or os.getenv("LITELLM_BASE_URL") or ""
            if subagent_key:
                env["LITELLM_API_KEY"] = subagent_key
            if litellm_base_url:
                cmd.extend(
                    self._format_provider_override(
                        "litellm",
                        "LiteLLM",
                        litellm_base_url,
                        "LITELLM_API_KEY" if subagent_key else None,
                    )
                )
        elif provider == "ollama":
            cmd.append("--oss")
            oss_base_url: Optional[str] = subagent_base_url or os.getenv("CODEX_OSS_BASE_URL")
            if oss_base_url:
                env["CODEX_OSS_BASE_URL"] = oss_base_url
        else:
            # Default to OpenAI provider (supports custom OPENAI_BASE_URL)
            if subagent_key:
                env["OPENAI_API_KEY"] = subagent_key
            if subagent_base_url:
                env["OPENAI_BASE_URL"] = subagent_base_url

        if subagent_model:
            cmd.extend(["--model", subagent_model])

        # If we have a custom prompt file, use experimental_instructions_file config
        if custom_prompt_file:
            # Use absolute path to avoid path resolution issues
            absolute_prompt_path: Path = custom_prompt_file.resolve()
            cmd.extend(["-c", f"experimental_instructions_file={absolute_prompt_path}"])

        cmd.append(task_description)

        process: Optional[asyncio.subprocess.Process] = None  # Track for cleanup on failure
        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=workspace_path,
                env=env,
                preexec_fn=os.setsid if hasattr(os, "setsid") else None,
            )

            self.instances[instance_id] = {
                "provider": "codex",
                "process": process,
                "task": task_description,
                "workspace_dir": workspace_name,
                "started_at": datetime.now(timezone.utc).isoformat(),
                "duration_minutes": duration_minutes,
                "log_dir": abs_workspace_path,
                "status": "running",
                "specialist": specialist,
                "subagent_provider": provider or "openai",
                "subagent_model": subagent_model,
            }

            logging.info(
                f"🚀 Spawned codex instance {instance_id} (PID: {process.pid})"
            )

            task: asyncio.Task[None] = asyncio.create_task(self._monitor_instance(instance_id))
            self.instances[instance_id]["monitor_task"] = task

            return True

        except Exception as e:
            logging.error(f"Failed to spawn instance {instance_id}: {e}")
            # Clean up orphaned process if it was created
            if process is not None:
                try:
                    process.kill()
                    await asyncio.wait_for(process.communicate(), timeout=2.0)
                except Exception:
                    pass  # Best effort cleanup
            return False

    async def terminate_instance(self, instance_id: str) -> bool:
        """Terminate a specific codex instance."""
        if instance_id not in self.instances:
            return False

        instance: Dict[str, Any] = self.instances[instance_id]
        process: asyncio.subprocess.Process = instance["process"]

        try:
            if process.returncode is None:
                logging.info(
                    f"🛑 Force killing instance {instance_id} (PID: {process.pid})"
                )

                try:
                    if hasattr(os, "killpg"):
                        os.killpg(os.getpgid(process.pid), signal.SIGKILL)
                    else:
                        process.kill()
                except (ProcessLookupError, OSError, ValueError):
                    pass

                try:
                    await asyncio.wait_for(process.wait(), timeout=1.0)
                except asyncio.TimeoutError:
                    logging.warning(f"Process {instance_id} still alive after SIGKILL")

            # Drain pipes to prevent resource leak
            try:
                await asyncio.wait_for(process.communicate(), timeout=2.0)
            except Exception:
                pass  # Best effort cleanup

            instance["status"] = "terminated"
            logging.info(f"✅ Terminated instance {instance_id}")
            return True

        except Exception as e:
            logging.error(f"Error terminating instance {instance_id}: {e}")
            return False

    async def get_active_instances(self) -> Dict[str, Dict[str, Any]]:
        """Get all active instances with their status."""
        active: Dict[str, Dict[str, Any]] = {}
        async with self._status_lock:
            for instance_id, info in self.instances.items():
                if info["status"] == "running":
                    process: asyncio.subprocess.Process = info["process"]
                    if process.returncode is not None:
                        info["status"] = (
                            "completed" if process.returncode == 0 else "failed"
                        )

                    active[instance_id] = {
                        "instance_id": instance_id,
                        "task_description": info["task"],
                        "started_at": info["started_at"],
                        "status": info["status"],
                        "workspace_dir": info["workspace_dir"],
                        "duration_minutes": info.get("duration_minutes", 60),
                        "provider": info.get("provider", "codex"),
                        "specialist": info.get("specialist"),
                        "subagent_provider": info.get("subagent_provider"),
                        "subagent_model": info.get("subagent_model"),
                    }

        return active

    async def _monitor_instance(self, instance_id: str) -> None:
        """Monitor an instance and update its status."""
        instance: Dict[str, Any] = self.instances[instance_id]
        process: asyncio.subprocess.Process = instance["process"]
        duration_minutes: int = instance["duration_minutes"]

        try:
            timeout_seconds: int = duration_minutes * 60
            await asyncio.wait_for(process.wait(), timeout=timeout_seconds)

            # Always drain pipes after process exits to prevent resource leak
            stdout: bytes = b""
            stderr: bytes = b""
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=5.0,  # Short timeout since process already exited
                )
            except asyncio.TimeoutError:
                logging.warning(f"Timeout draining pipes for {instance_id}")
            except Exception as e:
                logging.debug(f"Error draining pipes for {instance_id}: {e}")

            async with self._status_lock:
                if process.returncode == 0:
                    instance["status"] = "completed"
                    logging.info(f"✅ Instance {instance_id} completed successfully")
                elif process.returncode == -9:
                    instance["status"] = "terminated"
                    logging.info(f"🛑 Instance {instance_id} was terminated (SIGKILL)")
                    if stderr:
                        logging.debug(
                            f"Instance {instance_id} stderr (terminated): {stderr.decode()}"
                        )
                else:
                    instance["status"] = "failed"
                    logging.error(
                        f"❌ Instance {instance_id} failed with exit code {process.returncode}"
                    )
                    if stderr:
                        logging.error(
                            f"❌ Instance {instance_id} stderr: {stderr.decode()}"
                        )

        except asyncio.TimeoutError:
            logging.warning(
                f"⏰ Instance {instance_id} exceeded {duration_minutes}min limit, terminating"
            )
            await self.terminate_instance(instance_id)
            async with self._status_lock:
                instance["status"] = "timeout"

        except Exception as e:
            logging.error(f"Error monitoring instance {instance_id}: {e}")
            async with self._status_lock:
                instance["status"] = "error"
            # Attempt to drain pipes on exception too
            try:
                await asyncio.wait_for(process.communicate(), timeout=2.0)
            except Exception:
                pass  # Best effort cleanup

    async def send_followup(self, instance_id: str, message: str) -> bool:
        """Send a followup message to a running instance."""
        if instance_id not in self.instances:
            return False

        instance: Dict[str, Any] = self.instances[instance_id]
        if instance["status"] != "running":
            return False

        instance_log_dir: Path = instance["log_dir"]
        followup_file: Path = instance_log_dir / "followup_input.json"

        logging.info("🔧 Followup path details:")
        logging.info(f"   instance_log_dir: {instance_log_dir}")
        logging.info(f"   followup_file: {followup_file}")

        followup_data: Dict[str, str] = {
            "message": message,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        try:
            logging.info(f"🔧 Creating directory: {instance_log_dir}")
            instance_log_dir.mkdir(parents=True, exist_ok=True)

            logging.info(
                f"🔧 Writing followup data: {json.dumps(followup_data, indent=2)}"
            )
            async with aiofiles.open(followup_file, "w") as f:
                await f.write(json.dumps(followup_data, indent=2))

            if followup_file.exists():
                file_size: int = followup_file.stat().st_size
                logging.info(
                    f"✅ Followup file created successfully: {followup_file} ({file_size} bytes)"
                )
            else:
                logging.error(f"❌ Followup file was NOT created: {followup_file}")
                return False

            logging.info(f"📨 Sent followup to instance {instance_id}: {message}")
            return True

        except Exception as e:
            logging.error(f"💥 Error sending followup to instance {instance_id}: {e}")
            logging.error(f"📁 Attempted path: {followup_file}")
            import traceback

            logging.error(f"📁 Full traceback: {traceback.format_exc()}")
            return False

    async def check_for_responses(self) -> Dict[str, str]:
        """Check all instances for new responses waiting for followup."""
        responses: Dict[str, str] = {}

        for instance_id, instance in self.instances.items():
            if instance["status"] != "running":
                continue

            instance_log_dir: Path = instance["log_dir"]
            status_file: Path = instance_log_dir / "status.json"

            try:
                if status_file.exists():
                    async with aiofiles.open(status_file, "r") as f:
                        status_data: Dict[str, Any] = json.loads(await f.read())

                    if status_data.get("status") == "waiting_for_followup":
                        final_result_file: Path = instance_log_dir / "final_result.json"
                        if final_result_file.exists():
                            async with aiofiles.open(final_result_file, "r") as f:
                                final_result: Dict[str, Any] = json.loads(await f.read())

                            conversation: List[Dict[str, Any]] = final_result.get("conversation", [])
                            for msg in reversed(conversation):
                                if msg.get("role") == "assistant":
                                    responses[instance_id] = msg.get("content", "")
                                    break

            except Exception as e:
                logging.error(
                    f"Error checking response for instance {instance_id}: {e}"
                )

        return responses

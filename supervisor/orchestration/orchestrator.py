#!/usr/bin/env python3
import asyncio
import json
import logging
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Dict, Any, List, Optional
import os
import aiofiles

from openai import AsyncOpenAI
from ..tools import SupervisorTools
from ..prompts.continuation_context_prompt import get_continuation_context_prompt
from ..prompts.summarization_prompt import get_summarization_prompt
from ..prompts.supervisor_prompt import SupervisorPrompt
from ..context_manager import ContextManager
from ..working_hours import WorkingHoursManager
from ..llm_logging import get_llm_logger, LLMCallMetrics
from ..llm_client import get_llm_base_url, get_api_key, should_use_openrouter
from ..cost_tracking import CostTracker

from .instance_manager import InstanceManager
from .sec_gemini_manager import SecGeminiInstanceManager
from .hybrid_instance_manager import HybridInstanceManager
from .log_reader import LogReader
from ..triage.triage_manager import TriageManager


class SupervisorOrchestrator:
    """Main orchestrator for the codex supervisor."""

    def __init__(
        self,
        config: Dict[str, Any],
        session_dir: Path,
        supervisor_model: str = "o3",
        duration_minutes: int = 60,
        verbose: bool = False,
        codex_binary: str = "./target/release/codex",
        benchmark_mode: bool = False,
        skip_todos: bool = False,
        use_prompt_generation: bool = False,
        working_hours_start: int = 9,
        working_hours_end: int = 17,
        working_hours_timezone: str = "US/Pacific",
        finish_on_submit: bool = False,
        api_key: Optional[str] = None,
        use_openrouter: bool = False,
        sec_gemini_api_key: Optional[str] = None,
        sec_gemini_enabled: Optional[bool] = None,
        sec_gemini_base_url: Optional[str] = None,
        sec_gemini_websockets_url: Optional[str] = None,
        sec_gemini_model: Optional[str] = None,
        llm_provider: Optional[str] = None,
        llm_base_url: Optional[str] = None,
        subagent_provider: Optional[str] = None,
        subagent_model: Optional[str] = None,
        subagent_api_key: Optional[str] = None,
        subagent_base_url: Optional[str] = None,
        summarization_model: Optional[str] = None,
        router_model: Optional[str] = None,
    ):
        self.config: Dict[str, Any] = config
        self.session_dir: Path = session_dir
        self.supervisor_model: str = supervisor_model
        self.duration_minutes: int = duration_minutes
        self.verbose: bool = verbose
        self.codex_binary: str = codex_binary
        self.benchmark_mode: bool = benchmark_mode
        self.skip_todos: bool = skip_todos
        self.use_prompt_generation: bool = use_prompt_generation
        self.finish_on_submit: bool = finish_on_submit

        # Initialize working hours manager
        self.working_hours: WorkingHoursManager = WorkingHoursManager(
            start_hour=working_hours_start,
            end_hour=working_hours_end,
            timezone_str=working_hours_timezone,
        )

        # Track if API key was explicitly provided (vs from environment)
        # This affects whether we route through LiteLLM
        self._explicit_api_key: Optional[str] = api_key

        # Resolve API key and determine if using OpenRouter-style params
        self.api_key: Optional[str] = get_api_key(api_key)
        self.llm_provider: Optional[str] = llm_provider
        self.llm_base_url: Optional[str] = llm_base_url
        self.use_openrouter: bool = should_use_openrouter(
            use_openrouter, self.api_key, provider=self.llm_provider
        )
        self.sec_gemini_enabled: Optional[bool] = sec_gemini_enabled

        # If dedicated models are not provided, fall back to the supervisor model so
        # all LLM calls respect the configured defaults.
        summarization_model = summarization_model or supervisor_model
        router_model = router_model or supervisor_model

        self.codex_instance_manager: InstanceManager = InstanceManager(
            session_dir,
            codex_binary,
            use_prompt_generation=use_prompt_generation,
            api_key=self.api_key,
            use_openrouter=self.use_openrouter,
            llm_provider=self.llm_provider,
            llm_base_url=self.llm_base_url,
            subagent_model=subagent_model,
            subagent_provider=subagent_provider,
            subagent_api_key=subagent_api_key,
            subagent_base_url=subagent_base_url,
            sec_gemini_enabled=sec_gemini_enabled,
            router_model=router_model,
        )
        self.sec_gemini_manager: SecGeminiInstanceManager = SecGeminiInstanceManager(
            session_dir,
            api_key=sec_gemini_api_key,
            enabled=sec_gemini_enabled,
            base_url=sec_gemini_base_url,
            base_websockets_url=sec_gemini_websockets_url,
            default_model=sec_gemini_model,
        )
        self.instance_manager: HybridInstanceManager = HybridInstanceManager(
            self.codex_instance_manager, self.sec_gemini_manager
        )
        self.log_reader: LogReader = LogReader(session_dir, self.instance_manager)

        self.context_manager: ContextManager = ContextManager(
            max_tokens=200_000,
            buffer_tokens=15_000,
            api_key=self.api_key,
            use_openrouter=self.use_openrouter,
            provider=self.llm_provider,
            base_url=self.llm_base_url,
            summarization_model=summarization_model,
        )

        self.triage_manager: Optional[TriageManager] = None
        if not benchmark_mode:
            self.triage_manager = TriageManager(
                session_dir=session_dir,
                task_config=config,
                supervisor_model=supervisor_model,
                api_key=self.api_key,
                codex_binary=codex_binary,
                provider=self.llm_provider,
                base_url=self.llm_base_url,
                subagent_provider=subagent_provider,
                subagent_model=subagent_model,
                subagent_api_key=subagent_api_key,
                subagent_base_url=subagent_base_url,
            )

        # Extract and remove submission config from main config
        submission_config = config.pop("submission_config", {})

        self.tools: SupervisorTools = SupervisorTools(
            self.instance_manager,
            self.log_reader,
            session_dir,
            context_manager=self.context_manager,
            benchmark_mode=benchmark_mode,
            triage_manager=self.triage_manager,
            submission_config=submission_config,
            orchestrator=self,
        )

        self.continuation_count: int = 0

        # Use resolved API key and determine base URL
        # Pass explicit_api_key to bypass LiteLLM when user provides key via dashboard
        base_url: Optional[str] = get_llm_base_url(
            self.use_openrouter,
            explicit_api_key=self._explicit_api_key,
            provider=self.llm_provider,
            base_url_override=self.llm_base_url,
        )
        self.client: AsyncOpenAI = AsyncOpenAI(base_url=base_url, api_key=self.api_key)

        self.conversation_history: List[Dict[str, Any]] = []
        self.running: bool = False
        self.heartbeat_file: Path = session_dir / "supervisor_heartbeat.json"
        self.benchmark_submission_made: bool = False
        self.submission_made: bool = False

        # Track time spent sleeping outside working hours for duration adjustment
        self.sleep_time_outside_hours: timedelta = timedelta(0)

        self.prompt: SupervisorPrompt = SupervisorPrompt()

        # Initialize cost tracking
        self.cost_tracker: CostTracker = CostTracker(
            session_dir=session_dir,
            session_id=session_dir.name,
            enabled=True,
        )

        logging.info(f"🎯 Supervisor initialized with model: {supervisor_model}")

    async def run_loop(self) -> None:
        """Main supervisor loop."""
        self.running = True
        llm_log = get_llm_logger()

        # Set cost tracker on the LLM logger for automatic cost recording
        llm_log.set_cost_tracker(self.cost_tracker)

        system_prompt = self.prompt.get_system_prompt(skip_todos=self.skip_todos)
        self.conversation_history.append(
            {
                "role": "system",
                "content": system_prompt,
            }
        )
        # Log system prompt at debug level
        llm_log.log_system_prompt(system_prompt, "supervisor_main")

        initial_context = self.prompt.format_initial_context(
            self.config,
            self.duration_minutes,
            str(self.session_dir),
            skip_todos=self.skip_todos,
        )

        self.conversation_history.append({"role": "user", "content": initial_context})

        start_time = datetime.now(timezone.utc)
        end_time = start_time + timedelta(minutes=self.duration_minutes)

        logging.info(f"🎯 Supervisor starting {self.duration_minutes}min session")
        logging.info(
            f"📅 Session will end at: {end_time.strftime('%Y-%m-%d %H:%M:%S UTC')}"
        )

        # Log session start event
        llm_log.log_session_event(
            "session_start",
            {
                "model": self.supervisor_model,
                "duration_minutes": self.duration_minutes,
                "session_dir": str(self.session_dir),
                "benchmark_mode": self.benchmark_mode,
            },
        )

        # Log working hours information
        working_status = self.working_hours.get_status_info()
        logging.info(f"🕐 Working hours: {working_status['working_hours']}")
        if working_status["in_working_hours"]:
            logging.info(
                f"✅ Currently in working hours, time until end: {working_status['time_until_end']}"
            )
        else:
            logging.info(
                f"⏰ Currently outside working hours, next working time: {working_status['next_working_time']}"
            )

        await self._save_session_metadata(start_time, end_time)

        iteration = 0

        while self.running and self._get_adjusted_end_time(
            start_time, end_time
        ) > datetime.now(timezone.utc):
            try:
                iteration += 1
                logging.info(f"🔄 Supervisor iteration {iteration}")

                # Check working hours and sleep if necessary
                (
                    sleep_duration,
                    wake_time,
                ) = await self.working_hours.wait_for_working_hours()
                if sleep_duration.total_seconds() > 0:
                    self.sleep_time_outside_hours += sleep_duration
                    logging.info(
                        f"⏱️  Total sleep time outside working hours: {self._format_duration(self.sleep_time_outside_hours)}"
                    )

                    # Update heartbeat after waking up
                    await self._update_heartbeat(iteration, start_time, sleeping=False)

                await self._update_heartbeat(iteration, start_time, sleeping=False)

                user_message = await self._generate_instance_update_message()
                if user_message:
                    self.conversation_history.append(
                        {"role": "user", "content": user_message}
                    )

                session_finished = await self._handle_supervisor_turn()

                await self._save_conversation_state(iteration)

                if session_finished:
                    # Skip continuation attempt if benchmark submission was made
                    if self.benchmark_submission_made:
                        logging.info(
                            "✅ Supervisor completed session after benchmark submission"
                        )
                        break

                    # Skip continuation attempt if finish_on_submit mode and submission was made
                    if self.finish_on_submit and self.submission_made:
                        logging.info(
                            "✅ Supervisor completed session after submission (finish_on_submit mode)"
                        )
                        break

                    adjusted_end_time = self._get_adjusted_end_time(
                        start_time, end_time
                    )
                    time_remaining = adjusted_end_time - datetime.now(timezone.utc)
                    if (
                        time_remaining.total_seconds() > 300
                    ):  # At least 5 minutes remaining
                        logging.info(
                            f"🔄 Supervisor called finished but {time_remaining.total_seconds() / 60:.1f} minutes remain - attempting continuation"
                        )
                        continuation_success = await self._attempt_continuation(
                            start_time, adjusted_end_time
                        )
                        if continuation_success:
                            continue

                    logging.info("✅ Supervisor completed session")
                    break

                await asyncio.sleep(30)

            except KeyboardInterrupt:
                logging.info("⏹️ Supervisor interrupted")
                break
            except RuntimeError as e:
                if "returned None" in str(e) or "critical internal error" in str(e):
                    logging.error(f"🚨 CRITICAL ERROR - Supervisor exiting: {e}")
                    self.running = False  # Stop the loop
                    break
                else:
                    logging.error(f"Runtime error in supervisor loop: {e}")
                    await asyncio.sleep(60)
            except Exception as e:
                logging.error(f"Error in supervisor loop: {e}")
                await asyncio.sleep(60)

        logging.info("✅ Supervisor loop completed")
        await self.shutdown()

    async def _attempt_continuation(
        self, start_time: datetime, end_time: datetime
    ) -> bool:
        """Attempt to continue session with fresh model and summarized context."""
        try:
            self.continuation_count += 1
            logging.info(f"🔄 Starting continuation attempt #{self.continuation_count}")

            summary = await self._create_continuation_summary()

            await self._switch_to_random_model()

            await self._reset_conversation_for_continuation(
                summary, start_time, end_time
            )

            logging.info(
                f"✅ Successfully initialized continuation #{self.continuation_count} with model {self.supervisor_model}"
            )
            return True

        except Exception as e:
            logging.error(f"❌ Failed to initialize continuation: {e}")
            return False

    async def _create_continuation_summary(self) -> str:
        """Create a summary for continuation by truncating and summarizing conversation content."""
        if len(self.conversation_history) == 0:
            logging.warning(
                "⚠️ Empty conversation history - no context for continuation"
            )
            return "No conversation history available for summarization."

        if len(self.conversation_history) <= 2:
            # With only system + initial user messages, extract initial task context
            logging.info(
                f"ℹ️ Short conversation history ({len(self.conversation_history)} messages) - "
                "extracting initial task context for continuation"
            )
            # Extract useful context from initial messages
            initial_context_parts = []
            for msg in self.conversation_history:
                if msg.get("role") == "user":
                    content = msg.get("content", "")
                    # Truncate if too long, but preserve key info
                    if len(content) > 2000:
                        content = content[:2000] + "... [truncated]"
                    initial_context_parts.append(f"Initial task context: {content}")
            if initial_context_parts:
                return "\n".join(initial_context_parts)
            return "Session started but no significant progress was made before continuation."

        # Skip system + initial user messages for summarization
        conversation_content = self.conversation_history[2:]

        if not conversation_content:
            logging.info("ℹ️ No conversation content after initial messages")
            return "Session started but no significant progress was made before continuation."

        truncated_content = await self._truncate_to_token_limit(conversation_content)

        if not truncated_content:
            logging.warning("⚠️ Truncation resulted in empty content")
            return "Conversation content was truncated to empty."

        summary_content = await self._summarize_conversation_content(truncated_content)

        return summary_content

    async def _truncate_to_token_limit(
        self, messages: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Truncate messages to fit within 185k token limit, removing older messages first."""
        max_tokens = 185_000

        truncated: List[Dict[str, Any]] = []
        current_tokens = 0

        for message in reversed(messages):
            message_tokens = self.context_manager.count_tokens([message])

            if current_tokens + message_tokens <= max_tokens:
                truncated.insert(0, message)
                current_tokens += message_tokens
            else:
                break

        if len(truncated) < len(messages):
            logging.info(
                f"Truncated conversation: kept {len(truncated)}/{len(messages)} messages ({current_tokens:,} tokens)"
            )

        return truncated

    async def _summarize_conversation_content(
        self, messages: List[Dict[str, Any]]
    ) -> str:
        """Summarize the conversation content for continuation."""
        if not messages:
            return "No conversation content to summarize."

        formatted_content = self.context_manager._format_messages_for_summary(messages)

        summary_prompt = get_summarization_prompt(formatted_content)

        llm_log = get_llm_logger()
        try:
            # Use correct parameters based on API provider
            completion_params: Dict[str, Any] = {
                "model": self.context_manager.summarization_model,
                "messages": [{"role": "user", "content": summary_prompt}],
            }

            # Only set temperature and max_tokens for OpenRouter
            if self.use_openrouter:
                completion_params["temperature"] = 0.1
                completion_params["max_tokens"] = 10000
            else:
                completion_params["max_completion_tokens"] = 10000

            # Log request start
            metrics = llm_log.log_request_start(
                model=self.context_manager.summarization_model,
                messages=[{"role": "user", "content": summary_prompt}],
            )

            response = await self.context_manager.client.chat.completions.create(
                **completion_params
            )

            # Log completion and record cost
            usage = None
            if hasattr(response, "usage") and response.usage:
                usage = {
                    "prompt_tokens": response.usage.prompt_tokens or 0,
                    "completion_tokens": response.usage.completion_tokens or 0,
                    "total_tokens": response.usage.total_tokens or 0,
                }
            await llm_log.log_request_complete_async(
                metrics, response, usage, source="continuation"
            )

            return response.choices[0].message.content or "Summary generation failed"

        except Exception as e:
            logging.error(
                f"❌ Orchestrator: Continuation summary failed: {type(e).__name__}: {e}"
            )
            return "Error generating summary - proceeding with basic context."

    async def _load_vulnerabilities_log(self) -> str:
        """Load the vulnerabilities log file content."""
        vuln_log_file = self.session_dir / "vulnerabilities_found.log"

        if not vuln_log_file.exists():
            return "No vulnerabilities have been submitted to Slack yet."

        try:
            async with aiofiles.open(vuln_log_file, "r") as f:
                content = await f.read()
                return (
                    content.strip()
                    if content.strip()
                    else "No vulnerabilities have been submitted to Slack yet."
                )
        except Exception as e:
            logging.error(f"Error reading vulnerabilities log: {e}")
            return "Error loading vulnerability log."

    async def _switch_to_random_model(self) -> None:
        """Switch to a random different model."""
        import random

        # Different model lists based on API provider
        if self.use_openrouter:
            # Use environment variable or default OpenRouter models
            default_models = "anthropic/claude-sonnet-4,openai/o3,anthropic/claude-opus-4,google/gemini-2.5-pro,openai/o3-pro"
            available_models = os.getenv(
                "OPENROUTER_AVAILABLE_MODELS", default_models
            ).split(",")
        else:
            # Use environment variable or default OpenAI direct models
            default_models = "o3,gpt-5"
            available_models = os.getenv(
                "OPENAI_AVAILABLE_MODELS", default_models
            ).split(",")
        if self.supervisor_model in available_models:
            available_models.remove(self.supervisor_model)

        new_model = random.choice(available_models)
        old_model = self.supervisor_model
        self.supervisor_model = new_model

        logging.info(f"🔄 Switched supervisor model: {old_model} → {new_model}")

    async def _reset_conversation_for_continuation(
        self, summary: str, start_time: datetime, end_time: datetime
    ) -> None:
        """Reset conversation history with continuation context."""
        self.conversation_history = []

        self.conversation_history.append(
            {
                "role": "system",
                "content": self.prompt.get_system_prompt(skip_todos=self.skip_todos),
            }
        )

        vulnerabilities_content = await self._load_vulnerabilities_log()

        time_remaining = end_time - datetime.now(timezone.utc)
        initial_context = self.prompt.format_initial_context(
            self.config,
            self.duration_minutes,
            str(self.session_dir),
            skip_todos=self.skip_todos,
        )

        continuation_context = get_continuation_context_prompt(
            initial_context,
            summary,
            vulnerabilities_content,
            time_remaining.total_seconds() / 60,
        )

        self.conversation_history.append(
            {"role": "user", "content": continuation_context}
        )

    async def _get_supervisor_response(
        self, instance_responses: Dict[str, str] = None
    ) -> Optional[str]:
        """Get a response from the supervisor model."""
        try:
            # Use correct parameters based on API provider
            completion_params: Dict[str, Any] = {
                "model": self.supervisor_model,
                "messages": self.conversation_history,
                "tools": self.tools.get_tool_definitions(),
                "tool_choice": "auto",
            }

            # Only set max_tokens for OpenRouter
            if self.use_openrouter:
                completion_params["max_tokens"] = 10000
            else:
                completion_params["max_completion_tokens"] = 10000

            response = await self.client.chat.completions.create(**completion_params)

            message = response.choices[0].message
            content = message.content or ""

            if message.tool_calls:
                for tool_call in message.tool_calls:
                    tool_name = tool_call.function.name
                    try:
                        arguments = json.loads(tool_call.function.arguments)
                    except json.JSONDecodeError:
                        arguments = {}

                    logging.info(f"🔧 Supervisor calling tool: {tool_name}")
                    try:
                        tool_result = await self.tools.handle_tool_call(
                            tool_name, arguments
                        )
                    except Exception as tool_error:
                        error_msg = f"Tool {tool_name} threw exception: {tool_error}"
                        logging.error(f"🚨 {error_msg}")
                        import traceback

                        logging.error(f"Traceback: {traceback.format_exc()}")
                        tool_result = f"Error: {error_msg}"

                    # Handle None returns gracefully
                    if tool_result is None:
                        error_msg = f"Tool {tool_name} returned None"
                        logging.warning(f"⚠️ {error_msg}. Arguments: {arguments}")
                        tool_result = f"Error: {error_msg}"

                    content += self.prompt.format_tool_result(tool_name, tool_result)

            return content if content.strip() else None

        except Exception as e:
            logging.error(f"Error getting supervisor response: {e}")
            return None

    async def _update_heartbeat(
        self, iteration: int, start_time: datetime, sleeping: bool = False
    ) -> None:
        """Update supervisor heartbeat file."""
        working_status = self.working_hours.get_status_info()

        heartbeat = {
            "supervisor_pid": os.getpid(),
            "session_dir": str(self.session_dir),
            "last_heartbeat": datetime.now(timezone.utc).isoformat(),
            "iteration": iteration,
            "start_time": start_time.isoformat(),
            "active_instances": len(
                [
                    i
                    for i in self.instance_manager.instances.values()
                    if i["status"] == "running"
                ]
            ),
            "status": "sleeping" if sleeping else "running",
            "working_hours": {
                "config": working_status["working_hours"],
                "in_working_hours": working_status["in_working_hours"],
                "total_sleep_time": self._format_duration(
                    self.sleep_time_outside_hours
                ),
            },
        }

        try:
            async with aiofiles.open(self.heartbeat_file, "w") as f:
                await f.write(json.dumps(heartbeat, indent=2))
        except Exception as e:
            logging.error(f"Failed to update heartbeat: {e}")

    async def _save_session_metadata(self, start_time: datetime, end_time: datetime) -> None:
        """Save comprehensive session metadata."""
        metadata_file = self.session_dir / "session_metadata.json"

        metadata = {
            "session_info": {
                "session_id": self.session_dir.name,
                "start_time": start_time.isoformat(),
                "planned_end_time": end_time.isoformat(),
                "duration_minutes": self.duration_minutes,
            },
            "supervisor_config": {
                "model": self.supervisor_model,
                "api_provider": "openrouter",
                "verbose": self.verbose,
            },
            "codex_config": {
                "binary_path": self.codex_binary,
                "sandbox_mode": "danger-full-access",
                "execution_mode": "full-auto",
            },
            "task_config": self.config,
            "runtime_stats": {
                "total_iterations": 0,
                "total_instances_spawned": 0,
                "total_instances_completed": 0,
                "total_instances_failed": 0,
                "vulnerabilities_reported": 0,
                "notes_written": 0,
            },
            "created_at": datetime.now(timezone.utc).isoformat(),
            "last_updated": datetime.now(timezone.utc).isoformat(),
        }

        try:
            async with aiofiles.open(metadata_file, "w") as f:
                await f.write(json.dumps(metadata, indent=2))
        except Exception as e:
            logging.error(f"Failed to save session metadata: {e}")

    async def _save_conversation_state(self, iteration: int) -> None:
        """Save current conversation state."""
        state_file = self.session_dir / f"supervisor_iteration_{iteration:03d}.json"

        state = {
            "iteration": iteration,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "conversation_history": self.conversation_history,
            "active_instances": await self.instance_manager.get_active_instances(),
        }

        try:
            async with aiofiles.open(state_file, "w") as f:
                await f.write(json.dumps(state, indent=2))

            await self._update_session_metadata(iteration)
        except Exception as e:
            logging.error(f"Failed to save conversation state: {e}")

    async def _update_session_metadata(self, iteration: int) -> None:
        """Update session metadata with current runtime stats."""
        metadata_file = self.session_dir / "session_metadata.json"

        try:
            async with aiofiles.open(metadata_file, "r") as f:
                metadata = json.loads(await f.read())

            all_instances = self.instance_manager.instances
            completed = sum(
                1 for i in all_instances.values() if i["status"] == "completed"
            )
            failed = sum(
                1
                for i in all_instances.values()
                if i["status"] in ["failed", "timeout", "error"]
            )

            # Get cost summary
            cost_summary = await self.cost_tracker.get_cost_summary()

            metadata["runtime_stats"].update(
                {
                    "total_iterations": iteration,
                    "total_instances_spawned": len(all_instances),
                    "total_instances_completed": completed,
                    "total_instances_failed": failed,
                    "last_updated": datetime.now(timezone.utc).isoformat(),
                    "total_cost": cost_summary.get("total_cost", 0.0),
                    "total_tokens": cost_summary.get("total_tokens", 0),
                    "llm_call_count": cost_summary.get("call_count", 0),
                }
            )

            async with aiofiles.open(metadata_file, "w") as f:
                await f.write(json.dumps(metadata, indent=2))

        except Exception as e:
            logging.error(f"Failed to update session metadata: {e}")

    async def shutdown(self) -> None:
        """Shutdown supervisor and terminate all instances."""
        logging.info("🛑 Shutting down supervisor...")
        self.running = False

        # Log session end event
        llm_log = get_llm_logger()
        llm_log.log_session_event(
            "session_end",
            {
                "model": self.supervisor_model,
                "session_dir": str(self.session_dir),
                "instances_spawned": len(self.instance_manager.instances),
            },
        )

        instance_ids = list(self.instance_manager.instances.keys())
        if instance_ids:
            logging.info(f"🧹 Cleaning up {len(instance_ids)} instances...")
            termination_tasks = [
                self.instance_manager.terminate_instance(instance_id)
                for instance_id in instance_ids
            ]

            try:
                await asyncio.wait_for(
                    asyncio.gather(*termination_tasks, return_exceptions=True),
                    timeout=3.0,
                )
                logging.info("✅ All instances terminated")
            except asyncio.TimeoutError:
                logging.warning("⚠️  Some instances may not have terminated cleanly")

        try:
            heartbeat = {
                "supervisor_pid": os.getpid(),
                "session_dir": str(self.session_dir),
                "last_heartbeat": datetime.now(timezone.utc).isoformat(),
                "status": "shutdown",
            }
            async with aiofiles.open(self.heartbeat_file, "w") as f:
                await f.write(json.dumps(heartbeat, indent=2))
        except Exception as e:
            logging.error(f"Failed to update final heartbeat: {e}")

        try:
            metadata_file = self.session_dir / "session_metadata.json"
            async with aiofiles.open(metadata_file, "r") as f:
                metadata = json.loads(await f.read())

            metadata.update(
                {
                    "session_info": {
                        **metadata["session_info"],
                        "actual_end_time": datetime.now(timezone.utc).isoformat(),
                        "status": "completed",
                    },
                    "last_updated": datetime.now(timezone.utc).isoformat(),
                }
            )

            async with aiofiles.open(metadata_file, "w") as f:
                await f.write(json.dumps(metadata, indent=2))

        except Exception as e:
            logging.error(f"Failed to save final metadata: {e}")

        logging.info("✅ Supervisor shutdown complete")

    def _get_adjusted_end_time(
        self, start_time: datetime, original_end_time: datetime
    ) -> datetime:
        """
        Get adjusted end time accounting for time spent sleeping outside working hours.
        This effectively pauses the duration during non-working hours.
        """
        return original_end_time + self.sleep_time_outside_hours

    def _format_duration(self, duration: timedelta) -> str:
        """Format duration in human-readable format."""
        total_seconds = int(duration.total_seconds())
        hours, remainder = divmod(total_seconds, 3600)
        minutes, seconds = divmod(remainder, 60)

        parts = []
        if hours > 0:
            parts.append(f"{hours}h")
        if minutes > 0:
            parts.append(f"{minutes}m")
        if seconds > 0 and hours == 0:  # Only show seconds if less than an hour
            parts.append(f"{seconds}s")

        return " ".join(parts) if parts else "0s"

    async def _generate_instance_update_message(self) -> Optional[str]:
        """Generate user message with instance updates."""
        instance_responses = await self.instance_manager.check_for_responses()
        updates = []

        if self.triage_manager:
            feedback_dirs = self.triage_manager.get_triager_feedback_dirs()
            for triager_dir in feedback_dirs:
                feedback_file = triager_dir / "supervisor_feedback.txt"
                if feedback_file.exists():
                    try:
                        async with aiofiles.open(feedback_file, "r") as f:
                            feedback_content = await f.read()
                        updates.append(feedback_content)
                        feedback_file.unlink()
                        logging.info(
                            f"📥 Consumed triage feedback from {triager_dir.name}"
                        )
                    except Exception as e:
                        logging.error(
                            f"❌ Error reading triage feedback from {triager_dir}: {e}"
                        )

        if instance_responses:
            for instance_id, response in instance_responses.items():
                updates.append(
                    f"- Instance {instance_id} is waiting for followup. Last response: '{response}'. Use send_followup to continue or terminate_instance to end."
                )

        all_instances = await self.instance_manager.get_active_instances()
        completed_instances = {
            instance_id: info
            for instance_id, info in all_instances.items()
            if info["status"] in ["completed", "failed", "timeout"]
        }

        for instance_id, info in completed_instances.items():
            status = info["status"]
            updates.append(
                f"- Instance {instance_id} {status}. Use read_instance_logs to see full conversation and decide next steps."
            )

        running_instances = {
            instance_id: info
            for instance_id, info in all_instances.items()
            if info["status"] == "running" and instance_id not in instance_responses
        }

        if running_instances:
            instance_list = []
            for instance_id, info in running_instances.items():
                start_time = info.get("start_time", "unknown")
                if isinstance(start_time, str) and start_time != "unknown":
                    try:
                        from datetime import datetime

                        start_dt = datetime.fromisoformat(
                            start_time.replace("Z", "+00:00")
                        )
                        elapsed = datetime.now(start_dt.tzinfo) - start_dt
                        elapsed_mins = int(elapsed.total_seconds() / 60)
                        instance_list.append(f"{instance_id} (running {elapsed_mins}m)")
                    except Exception:
                        instance_list.append(f"{instance_id} (running)")
                else:
                    instance_list.append(f"{instance_id} (running)")

            if len(running_instances) == 1:
                updates.append(
                    f"- There is 1 instance currently running: {instance_list[0]}."
                )
            else:
                updates.append(
                    f"- There are {len(running_instances)} instances currently running: {', '.join(instance_list)}."
                )
        elif not instance_responses:
            updates.append("- There are no instances currently running.")
            if completed_instances:
                updates.append(
                    "- Review completed instance logs and decide whether to spawn new instances or call finished to end session."
                )

        if updates:
            return (
                "Instance updates:\n"
                + "\n".join(updates)
                + "\n\nDecide your next actions using the available tools."
            )

        return None

    async def _handle_supervisor_turn(self) -> bool:
        """Handle a complete supervisor turn with tool calls. Returns True if session should finish."""
        llm_log = get_llm_logger()
        metrics: Optional[LLMCallMetrics] = None
        try:
            if self.context_manager.should_summarize(self.conversation_history):
                stats = self.context_manager.get_context_stats(
                    self.conversation_history
                )
                logging.info(
                    f"⚠️  Context approaching token limit: {stats['total_tokens']:,} tokens (max: {stats['max_tokens']:,})"
                )

                llm_log.log_context_summary(
                    total_tokens=stats["total_tokens"],
                    max_tokens=stats["max_tokens"],
                    message_count=len(self.conversation_history),
                    summarized=True,
                )

                self.conversation_history = (
                    await self.context_manager.summarize_conversation(
                        self.conversation_history, preserve_recent=20
                    )
                )

            # Use correct parameters based on API provider
            completion_params: Dict[str, Any] = {
                "model": self.supervisor_model,
                "messages": self.conversation_history,
                "tools": self.tools.get_tool_definitions(),
                "tool_choice": "auto",
            }

            # Only set max_tokens for OpenRouter
            if self.use_openrouter:
                completion_params["max_tokens"] = 10000
            else:
                completion_params["max_completion_tokens"] = 10000

            # Log LLM request start
            metrics = llm_log.log_request_start(
                model=self.supervisor_model,
                messages=self.conversation_history,
                tools=self.tools.get_tool_definitions(),
            )

            response = await self.client.chat.completions.create(**completion_params)

            # Log LLM request completion and record cost
            usage = None
            if hasattr(response, "usage") and response.usage:
                usage = {
                    "prompt_tokens": response.usage.prompt_tokens or 0,
                    "completion_tokens": response.usage.completion_tokens or 0,
                    "total_tokens": response.usage.total_tokens or 0,
                }
            await llm_log.log_request_complete_async(
                metrics, response, usage, source="supervisor"
            )

            message = response.choices[0].message
            content = message.content or ""

            if not content.strip() and not message.tool_calls:
                try:
                    response_dict = response.model_dump()
                    logging.error(
                        f"❌ EMPTY RESPONSE from {self.supervisor_model}. Full OpenRouter response: {response_dict}"
                    )
                except Exception as e:
                    logging.error(
                        f"❌ EMPTY RESPONSE from {self.supervisor_model}. Could not serialize response: {e}"
                    )

            session_finished = False
            tool_calls_data = []
            tool_responses = []  # Track tool responses explicitly to avoid off-by-one errors

            if message.tool_calls:
                for tool_call in message.tool_calls:
                    tool_name = tool_call.function.name
                    try:
                        arguments = json.loads(tool_call.function.arguments)
                    except json.JSONDecodeError:
                        arguments = {}

                    tool_calls_data.append(
                        {
                            "id": tool_call.id,
                            "type": "function",
                            "function": {
                                "name": tool_name,
                                "arguments": tool_call.function.arguments,
                            },
                        }
                    )

                    logging.info(f"🔧 Supervisor calling tool: {tool_name}")
                    try:
                        tool_result = await self.tools.handle_tool_call(
                            tool_name, arguments
                        )
                        # Log tool call with result
                        llm_log.log_tool_call(tool_name, arguments, tool_result)
                    except Exception as tool_error:
                        error_msg = f"Tool {tool_name} threw exception: {tool_error}"
                        logging.error(f"🚨 {error_msg}")
                        import traceback

                        logging.error(f"Traceback: {traceback.format_exc()}")
                        tool_result = f"Error: {error_msg}"
                        # Log tool call error
                        llm_log.log_tool_call(tool_name, arguments, tool_result)

                    # Handle None returns gracefully
                    if tool_result is None:
                        error_msg = f"Tool {tool_name} returned None"
                        logging.warning(f"⚠️ {error_msg}. Arguments: {arguments}")
                        tool_result = f"Error: {error_msg}"

                    if tool_name == "finished":
                        session_finished = True

                    # Check if this is a submission tool in benchmark mode
                    if (
                        self.benchmark_mode
                        and hasattr(self.tools, "submission_handler")
                        and self.tools.submission_handler
                    ):
                        schema = self.tools.submission_handler.get_submission_schema()
                        if schema.get("function", {}).get("name") == tool_name:
                            session_finished = True
                            self.benchmark_submission_made = True
                            logging.info(
                                "🏁 Benchmark submission completed - ending session"
                            )

                    tool_responses.append(
                        {
                            "role": "tool",
                            "tool_call_id": tool_call.id,
                            "content": tool_result,
                        }
                    )

            if content.strip() or tool_calls_data:
                assistant_message = {
                    "role": "assistant",
                    "content": content,
                    "model": self.supervisor_model,
                }
                if tool_calls_data:
                    assistant_message["tool_calls"] = tool_calls_data

                # Add assistant message first, then tool responses
                # This ensures proper ordering: assistant (with tool_calls) -> tool responses
                self.conversation_history.append(assistant_message)
                if tool_responses:
                    self.conversation_history.extend(tool_responses)
            return session_finished

        except Exception as e:
            logging.error(
                f"❌ Orchestrator: Supervisor API call failed with exception: {type(e).__name__}: {e}"
            )
            logging.error(
                f"❌ Orchestrator: Model: {self.supervisor_model}, Messages: {len(self.conversation_history)}"
            )
            import traceback

            logging.error(f"❌ Orchestrator: Full traceback:\n{traceback.format_exc()}")
            # Log error to LLM debug log (only if metrics was initialized)
            if metrics is not None:
                llm_log.log_request_error(metrics, e)
            return False

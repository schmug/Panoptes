import asyncio
import os
import yaml
import logging
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from ..orchestration import SupervisorOrchestrator
from ..todo_generator import TodoGenerator
from ..cost_tracking import load_session_costs, format_cost
from ..nuclei_prescan import run_nuclei_prescan
from .settings import settings_store


def setup_session_logging(
    session_dir: Path, verbose: bool = False
) -> logging.FileHandler:
    """Setup file logging for a session. Returns the handler so it can be removed later."""
    log_file = session_dir / "supervisor.log"
    level = logging.DEBUG if verbose else logging.INFO

    # Create a file handler for this session
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(level)
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
    )

    # Add handler to root logger
    root_logger = logging.getLogger()
    root_logger.addHandler(file_handler)

    # Ensure root logger level is appropriate
    if root_logger.level > level:
        root_logger.setLevel(level)

    return file_handler


class SupervisorRegistry:
    def __init__(self, logs_dir: Path = Path("./logs")):
        self.logs_dir = logs_dir
        self.sessions: Dict[str, SupervisorOrchestrator] = {}
        self.background_tasks: Dict[str, asyncio.Task] = {}
        self.log_handlers: Dict[str, logging.FileHandler] = {}
        self.logs_dir.mkdir(parents=True, exist_ok=True)

    def _generate_session_id(self) -> str:
        return f"session_{int(datetime.now(timezone.utc).timestamp())}"

    async def start_session(
        self,
        config: Optional[Dict[str, Any]] = None,
        duration: int = 60,
        model: Optional[str] = None,
        supervisor_provider: Optional[str] = None,
        subagent_model: Optional[str] = None,
        subagent_provider: Optional[str] = None,
        skip_todos: bool = False,
        benchmark_mode: bool = False,
        use_prompt_generation: bool = False,
        prescan: bool = False,
        resume_id: Optional[str] = None,
        verbose: bool = False,
        codex_binary: str = os.environ.get(
            "CODEX_BINARY", "./codex-rs/target/release/codex"
        ),
        finish_on_submit: bool = False,
        working_hours_start: int = 9,
        working_hours_end: int = 17,
        working_hours_timezone: str = "US/Pacific",
        openai_key: Optional[str] = None,
        openrouter_key: Optional[str] = None,
        sec_gemini_key: Optional[str] = None,
        litellm_key: Optional[str] = None,
    ) -> str:
        if resume_id:
            session_id = resume_id
            session_dir = self.logs_dir / f"supervisor_{session_id}"
            if not session_dir.exists():
                # Try absolute path or just the dirname
                session_dir = Path(resume_id)
                if not session_dir.exists():
                    raise ValueError(f"Resume directory not found: {resume_id}")

            # Load config from resume dir if not provided
            if not config:
                metadata_file = session_dir / "session_metadata.json"
                if metadata_file.exists():
                    import json

                    with open(metadata_file, "r") as f:
                        meta = json.load(f)
                        config = meta.get("task_config")

                if not config:
                    # Fallback to looking for yaml
                    configs = list(session_dir.glob("*.yaml"))
                    if configs:
                        with open(configs[0], "r") as f:
                            config = yaml.safe_load(f)

        if not config:
            raise ValueError("Could not find configuration for session resumption")

            # Setup file logging for resumed session
            file_handler = setup_session_logging(session_dir, verbose)
            self.log_handlers[session_id] = file_handler

            logging.info(f"🔄 Resuming session {session_id} from {session_dir}")
        else:
            session_id = self._generate_session_id()
            session_dir = self.logs_dir / f"supervisor_{session_id}"
            session_dir.mkdir(parents=True, exist_ok=True)
            logging.info(f"🚀 Starting new session {session_id} in {session_dir}")

        # Setup file logging for this session
        file_handler = setup_session_logging(session_dir, verbose)
        self.log_handlers[session_id] = file_handler

        if not resume_id or prescan:
            try:
                prescan_result = await run_nuclei_prescan(
                    config, session_dir, force=prescan
                )
                if prescan_result:
                    config.setdefault("nuclei", {})
                    config["nuclei"]["prescan_results"] = prescan_result
                    summary = prescan_result.get("summary", {})
                    logging.info(
                        "✅ Nuclei prescan complete: %s findings (raw=%s)",
                        summary.get("total_filtered", 0),
                        summary.get("total_raw", 0),
                    )
            except Exception as exc:
                logging.error("Nuclei prescan failed: %s", exc)

        # Filter out empty strings - treat them as None
        openrouter_key = (
            openrouter_key if openrouter_key and openrouter_key.strip() else None
        )
        openai_key = openai_key if openai_key and openai_key.strip() else None
        sec_gemini_key = (
            sec_gemini_key if sec_gemini_key and sec_gemini_key.strip() else None
        )
        litellm_key = litellm_key if litellm_key and litellm_key.strip() else None

        settings = settings_store.load()

        def normalize_provider(value: Optional[str]) -> Optional[str]:
            if not value:
                return None
            normalized = value.strip().lower()
            return normalized or None

        supervisor_provider = normalize_provider(
            supervisor_provider
        ) or normalize_provider(settings.session_defaults.supervisor_provider)
        subagent_provider = normalize_provider(subagent_provider) or normalize_provider(
            settings.session_defaults.subagent_provider
        )

        if not supervisor_provider:
            if openrouter_key:
                supervisor_provider = "openrouter"
            elif openai_key:
                supervisor_provider = "openai"
            elif settings.api_keys.litellm_base_url or os.getenv("LITELLM_BASE_URL"):
                supervisor_provider = "litellm"
            elif settings.api_keys.openrouter_key or os.getenv("OPENROUTER_API_KEY"):
                supervisor_provider = "openrouter"
            else:
                supervisor_provider = "openai"

        if not subagent_provider:
            subagent_provider = supervisor_provider

        allowed_providers = {"litellm", "openai", "openrouter", "ollama"}
        if supervisor_provider not in allowed_providers:
            supervisor_provider = "openai"
        if subagent_provider not in allowed_providers:
            subagent_provider = supervisor_provider

        litellm_base_url = settings.api_keys.litellm_base_url or os.getenv(
            "LITELLM_BASE_URL"
        )
        ollama_url = settings.api_keys.ollama_url or os.getenv("OLLAMA_BASE_URL")

        if not openrouter_key:
            openrouter_key = settings.api_keys.openrouter_key or os.getenv(
                "OPENROUTER_API_KEY"
            )
        if not openai_key:
            openai_key = settings.api_keys.openai_key or os.getenv("OPENAI_API_KEY")
        if not litellm_key:
            litellm_key = settings.api_keys.litellm_key or os.getenv("LITELLM_API_KEY")
        if not sec_gemini_key:
            sec_gemini_key = settings.api_keys.sec_gemini_key or os.getenv(
                "SEC_GEMINI_API_KEY"
            )

        sec_gemini_base_url = settings.api_keys.sec_gemini_base_url or os.getenv(
            "SEC_GEMINI_BASE_URL"
        )
        sec_gemini_websockets_url = (
            settings.api_keys.sec_gemini_websockets_url
            or os.getenv("SEC_GEMINI_WEBSOCKETS_URL")
        )
        sec_gemini_model = settings.api_keys.sec_gemini_model or os.getenv(
            "SEC_GEMINI_MODEL"
        )

        api_key = None
        use_openrouter = supervisor_provider in {"openrouter", "litellm", "ollama"}
        llm_base_url = None
        if supervisor_provider == "openrouter":
            api_key = openrouter_key
        elif supervisor_provider == "openai":
            api_key = openai_key
        elif supervisor_provider == "litellm":
            api_key = litellm_key or openrouter_key or openai_key or "litellm"
            llm_base_url = litellm_base_url
        elif supervisor_provider == "ollama":
            api_key = "ollama"
            llm_base_url = ollama_url

        if supervisor_provider in {"openai", "openrouter"} and not api_key:
            raise ValueError(
                "API key not found (provide in request, configure in settings, "
                "or set environment variables)"
            )

        sec_gemini_enabled = settings.api_keys.sec_gemini_enabled
        if sec_gemini_enabled is None:
            sec_gemini_enabled_env = os.getenv("SEC_GEMINI_ENABLED", "").strip().lower()
            if sec_gemini_enabled_env in {"1", "true", "yes", "on"}:
                sec_gemini_enabled = True
            elif sec_gemini_enabled_env in {"0", "false", "no", "off"}:
                sec_gemini_enabled = False
            elif sec_gemini_key:
                sec_gemini_enabled = True

        def _normalize_model(value: Optional[str]) -> Optional[str]:
            if value is None:
                return None
            if isinstance(value, str):
                value = value.strip()
            return value or None

        model = _normalize_model(model) or _normalize_model(
            settings.session_defaults.supervisor_model
        )

        if not model:
            if supervisor_provider == "ollama":
                model = "llama3.2"
            elif use_openrouter:
                model = "openai/o4-mini"
            else:
                model = "o4-mini"

        if not subagent_model:
            subagent_model = settings.session_defaults.subagent_model or os.getenv(
                "SUBAGENT_MODEL"
            )

        # Load summarization and router models from settings or env vars
        summarization_model = _normalize_model(
            settings.session_defaults.summarization_model
        ) or _normalize_model(os.getenv("SUMMARIZATION_MODEL"))
        router_model = _normalize_model(
            settings.session_defaults.router_model
        ) or _normalize_model(os.getenv("ROUTER_MODEL"))

        # If no dedicated model is configured, inherit from the supervisor model
        if not summarization_model:
            summarization_model = model
        if not router_model:
            router_model = model

        subagent_api_key = None
        subagent_base_url = None
        if subagent_provider == "openrouter":
            subagent_api_key = openrouter_key
        elif subagent_provider == "openai":
            subagent_api_key = openai_key
        elif subagent_provider == "litellm":
            subagent_api_key = litellm_key or openrouter_key or openai_key or "litellm"
            subagent_base_url = litellm_base_url
        elif subagent_provider == "ollama":
            subagent_base_url = ollama_url

        # Handle TODOs if not skipped
        todo_file = session_dir / "supervisor_todo.json"
        if not skip_todos and not (resume_id and todo_file.exists()):
            try:
                config_content = yaml.dump(config, default_flow_style=False)
                todo_max_tokens = None
                if isinstance(config, dict):
                    todo_config = config.get("todo_generation") or {}
                    if isinstance(todo_config, dict):
                        raw_max_tokens = todo_config.get("max_tokens")
                        if isinstance(raw_max_tokens, str):
                            try:
                                raw_max_tokens = int(raw_max_tokens)
                            except ValueError:
                                raw_max_tokens = None
                        if (
                            isinstance(raw_max_tokens, (int, float))
                            and raw_max_tokens > 0
                        ):
                            todo_max_tokens = int(raw_max_tokens)
                # Ensure api_key is not None before creating TodoGenerator
                if api_key is None:
                    raise ValueError("API key is required for TODO generation")
                todo_generator = TodoGenerator(
                    api_key,
                    use_openrouter,
                    provider=supervisor_provider,
                    base_url=llm_base_url,
                )
                initial_todos = await todo_generator.generate_todos_from_config(
                    config_content,
                    max_tokens=todo_max_tokens,
                )
                await todo_generator.save_todos_to_file(initial_todos, todo_file)
            except Exception as e:
                logging.error(f"Failed to generate initial TODOs for {session_id}: {e}")

        orchestrator = SupervisorOrchestrator(
            config=config,
            session_dir=session_dir,
            supervisor_model=model,
            duration_minutes=duration,
            codex_binary=codex_binary,
            benchmark_mode=benchmark_mode,
            skip_todos=skip_todos,
            use_prompt_generation=use_prompt_generation,
            verbose=verbose,
            finish_on_submit=finish_on_submit,
            working_hours_start=working_hours_start,
            working_hours_end=working_hours_end,
            working_hours_timezone=working_hours_timezone,
            api_key=api_key,
            use_openrouter=use_openrouter,
            sec_gemini_api_key=sec_gemini_key,
            sec_gemini_enabled=sec_gemini_enabled,
            sec_gemini_base_url=sec_gemini_base_url,
            sec_gemini_websockets_url=sec_gemini_websockets_url,
            sec_gemini_model=sec_gemini_model,
            llm_provider=supervisor_provider,
            llm_base_url=llm_base_url,
            subagent_provider=subagent_provider,
            subagent_model=subagent_model,
            subagent_api_key=subagent_api_key,
            subagent_base_url=subagent_base_url,
            summarization_model=summarization_model,
            router_model=router_model,
        )

        self.sessions[session_id] = orchestrator
        task = asyncio.create_task(orchestrator.run_loop())
        self.background_tasks[session_id] = task

        return session_id

    def list_sessions(self) -> List[Dict[str, Any]]:
        result = []
        # First add active sessions from memory
        for session_id, orchestrator in self.sessions.items():
            # Load cost data for active sessions
            cost_data = load_session_costs(orchestrator.session_dir)
            total_cost = cost_data.get("total_cost", 0.0)

            result.append(
                {
                    "id": session_id,
                    "status": "active" if orchestrator.running else "finished",
                    "dir": str(orchestrator.session_dir),
                    "model": orchestrator.supervisor_model,
                    "duration": orchestrator.duration_minutes,
                    "total_cost": round(total_cost, 4),
                    "total_cost_formatted": format_cost(total_cost),
                }
            )

        # Then scan logs directory for other sessions
        for item in self.logs_dir.iterdir():
            if item.is_dir() and item.name.startswith("supervisor_session_"):
                sid = item.name.replace("supervisor_", "")
                if sid not in self.sessions:
                    # Load cost data for historical sessions
                    cost_data = load_session_costs(item)
                    total_cost = cost_data.get("total_cost", 0.0)

                    result.append(
                        {
                            "id": sid,
                            "status": "off-line",
                            "dir": str(item),
                            "total_cost": round(total_cost, 4),
                            "total_cost_formatted": format_cost(total_cost),
                        }
                    )
        return result

    def get_session(self, session_id: str) -> Optional[SupervisorOrchestrator]:
        return self.sessions.get(session_id)

    async def stop_session(self, session_id: str):
        orchestrator = self.sessions.get(session_id)
        if orchestrator:
            await orchestrator.shutdown()
            if session_id in self.background_tasks:
                self.background_tasks[session_id].cancel()
                try:
                    await self.background_tasks[session_id]
                except asyncio.CancelledError:
                    pass
                del self.background_tasks[session_id]
            del self.sessions[session_id]

            # Clean up file handler
            if session_id in self.log_handlers:
                handler = self.log_handlers[session_id]
                handler.close()
                logging.getLogger().removeHandler(handler)
                del self.log_handlers[session_id]


registry = SupervisorRegistry()

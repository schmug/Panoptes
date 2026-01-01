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

        # Get effective API key using priority: request > backend settings > env vars
        api_key, use_openrouter = settings_store.get_effective_api_key(
            openai_key=openai_key, openrouter_key=openrouter_key
        )

        if not api_key:
            raise ValueError(
                "API key not found (provide in request, configure in settings, "
                "or set environment variables)"
            )

        if not model:
            if use_openrouter:
                model = "openai/o4-mini"
            else:
                model = "o4-mini"

        # Handle TODOs if not skipped
        todo_file = session_dir / "supervisor_todo.json"
        if not skip_todos and not (resume_id and todo_file.exists()):
            try:
                config_content = yaml.dump(config, default_flow_style=False)
                todo_generator = TodoGenerator(api_key, use_openrouter)
                initial_todos = await todo_generator.generate_todos_from_config(
                    config_content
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

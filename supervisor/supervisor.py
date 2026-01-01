#!/usr/bin/env python3
import asyncio
import argparse
import yaml
import os
import signal
from pathlib import Path
from datetime import datetime, timezone
import logging
import sys
from typing import Optional

from dotenv import load_dotenv

load_dotenv()

from .orchestration import SupervisorOrchestrator  # noqa: E402
from .todo_generator import TodoGenerator  # noqa: E402
from .tracing import init_tracing, shutdown_tracing  # noqa: E402
from .llm_logging import init_llm_logging  # noqa: E402
from .nuclei import (  # noqa: E402
    DEFAULT_MAX_FINDINGS,
    DEFAULT_TIMEOUT_SECONDS,
    resolve_target,
    run_nuclei_scan,
)


def setup_logging(session_dir: Path, verbose: bool = False):
    """Setup logging for the supervisor."""
    log_file = session_dir / "supervisor.log"
    level = logging.DEBUG if verbose else logging.INFO

    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(levelname)s - %(message)s",
        handlers=[logging.FileHandler(log_file), logging.StreamHandler()],
    )

    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("openai").setLevel(logging.INFO)

    # Initialize LLM debug logging
    llm_logger = init_llm_logging(session_dir)
    llm_log_level = os.getenv("LLM_LOG_LEVEL", "1")
    logging.info(f"LLM debug logging initialized (level={llm_log_level})")
    return llm_logger


def load_config(config_file: Path) -> dict:
    """Load task configuration from YAML file."""
    with open(config_file, "r") as f:
        config = yaml.safe_load(f)

    # Resolve relative file paths to absolute paths relative to config file
    config_dir = config_file.parent.absolute()

    if "filepath" in config and not os.path.isabs(config["filepath"]):
        config["filepath"] = str(config_dir / config["filepath"])

    return config


def _get_nuclei_config(config: dict) -> dict:
    nuclei_config = config.get("nuclei")
    if isinstance(nuclei_config, dict):
        return nuclei_config
    return {}


async def _run_nuclei_prescan(
    config: dict,
    session_dir: Path,
    force: bool = False,
) -> Optional[dict]:
    nuclei_config = _get_nuclei_config(config)
    prescan_requested = force or nuclei_config.get("prescan", False)
    if not prescan_requested:
        return None

    if not force and nuclei_config.get("enabled") is False:
        logging.info("Skipping nuclei prescan (nuclei.enabled is false)")
        return None

    target = resolve_target(config, nuclei_config.get("target"))
    if not target:
        raise ValueError("No nuclei target found (set nuclei.target or config scope).")

    output_dir = session_dir / "nuclei"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "prescan.jsonl"

    return await run_nuclei_scan(
        target=target,
        templates=nuclei_config.get("templates"),
        severity=nuclei_config.get("severity"),
        exclude_patterns=nuclei_config.get("exclude"),
        output_path=output_path,
        templates_dir=nuclei_config.get("templates_dir"),
        nuclei_binary=nuclei_config.get("binary"),
        timeout_seconds=nuclei_config.get("timeout_seconds", DEFAULT_TIMEOUT_SECONDS),
        max_findings=nuclei_config.get("max_findings", DEFAULT_MAX_FINDINGS),
    )


async def main():
    parser = argparse.ArgumentParser(
        description="Codex Supervisor - AI Security Testing Orchestrator"
    )
    parser.add_argument(
        "--config-file",
        "-f",
        required=True,
        type=Path,
        help="Path to task configuration YAML",
    )
    parser.add_argument(
        "--duration", "-d", type=int, default=60, help="Duration to run (minutes)"
    )
    parser.add_argument(
        "--supervisor-model",
        "-m",
        default=None,
        help="Model for supervisor LLM (overrides environment variable)",
    )
    parser.add_argument("--resume-dir", type=Path, help="Resume from existing session")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose logging")
    parser.add_argument(
        "--codex-binary",
        default=os.environ.get("CODEX_BINARY", "./codex-rs/target/release/codex"),
        help="Path to codex binary (or set CODEX_BINARY env var)",
    )
    parser.add_argument(
        "--benchmark-mode",
        action="store_true",
        help="Enable benchmark mode (skip triage, direct to Slack)",
    )
    parser.add_argument(
        "--skip-todos",
        action="store_true",
        help="Skip the initial TODO generation step",
    )
    parser.add_argument(
        "--use-prompt-generation",
        action="store_true",
        help="Use LLM to generate custom system prompts instead of routing to predefined modes",
    )
    parser.add_argument(
        "--working-hours-start",
        type=int,
        default=9,
        help="Working hours start time (24-hour format, default: 9 for 9 AM)",
    )
    parser.add_argument(
        "--working-hours-end",
        type=int,
        default=17,
        help="Working hours end time (24-hour format, default: 17 for 5 PM)",
    )
    parser.add_argument(
        "--working-hours-timezone",
        default="US/Pacific",
        help="Timezone for working hours (default: US/Pacific)",
    )
    parser.add_argument(
        "--finish-on-submit",
        action="store_true",
        help="Finish session when a vulnerability is submitted (instead of continuing until duration expires)",
    )
    parser.add_argument(
        "--prescan",
        action="store_true",
        help="Run nuclei prescan before starting the supervisor (requires nuclei config)",
    )

    args = parser.parse_args()

    if not args.config_file.exists():
        print(f"❌ Config file not found: {args.config_file}")
        sys.exit(1)

    if args.resume_dir:
        session_dir = args.resume_dir
        if not session_dir.exists():
            print(f"❌ Resume directory not found: {session_dir}")
            sys.exit(1)
        print(f"🔄 Resuming supervisor session: {session_dir}")
    else:
        timestamp = int(datetime.now(timezone.utc).timestamp())
        session_dir = Path(f"./logs/supervisor_session_{timestamp}")
        session_dir.mkdir(parents=True, exist_ok=True)
        print(f"🚀 Starting new supervisor session: {session_dir}")

    setup_logging(session_dir, args.verbose)

    # Initialize Phoenix tracing (if enabled)
    if init_tracing():
        print("📊 Phoenix tracing enabled")

    try:
        config = load_config(args.config_file)
        print(f"✅ Loaded configuration from {args.config_file}")
    except Exception as e:
        logging.error(f"Failed to load config: {e}")
        sys.exit(1)

    if not args.resume_dir or args.prescan:
        try:
            prescan_result = await _run_nuclei_prescan(
                config, session_dir, force=args.prescan
            )
            if prescan_result:
                config.setdefault("nuclei", {})
                config["nuclei"]["prescan_results"] = prescan_result
                summary = prescan_result.get("summary", {})
                print(
                    "✅ Nuclei prescan complete: "
                    f"{summary.get('total_filtered', 0)} findings "
                    f"(raw={summary.get('total_raw', 0)})"
                )
        except Exception as e:
            logging.error(f"Nuclei prescan failed: {e}")
            print(f"⚠️  Continuing without nuclei prescan: {e}")

    api_key = os.getenv("OPENROUTER_API_KEY") or os.getenv("OPENAI_API_KEY")
    if not api_key:
        print(
            "❌ Either OPENROUTER_API_KEY or OPENAI_API_KEY environment variable is required"
        )
        print("💡 Create a .env file with: OPENROUTER_API_KEY=your-key-here")
        print("💡 Or use: OPENAI_API_KEY=your-key-here")
        sys.exit(1)

    if os.getenv("OPENROUTER_API_KEY"):
        print("✅ OpenRouter API key found")
    else:
        print("✅ OpenAI API key found")

    # Choose supervisor model based on environment or API provider
    if args.supervisor_model:
        supervisor_model = args.supervisor_model
    elif os.getenv("SUPERVISOR_MODEL"):
        supervisor_model = os.getenv("SUPERVISOR_MODEL")
    else:
        # Default based on API provider
        if os.getenv("OPENROUTER_API_KEY"):
            supervisor_model = "openai/o4-mini"  # OpenRouter format
        else:
            supervisor_model = "o4-mini"  # OpenAI direct format
    print(f"🤖 Using supervisor model: {supervisor_model}")

    if args.benchmark_mode:
        print("🏁 BENCHMARK MODE ENABLED - Triage process will be skipped")
    else:
        print("🔍 Normal mode - Vulnerabilities will go through triage process")

    if args.finish_on_submit:
        print(
            "⏹️  FINISH ON SUBMIT MODE ENABLED - Session will end after first submission"
        )

    codex_binary_path = Path(args.codex_binary).resolve()
    if not codex_binary_path.exists():
        print(f"❌ Codex binary not found: {codex_binary_path}")
        sys.exit(1)
    print(f"✅ Codex binary found: {codex_binary_path}")

    todo_file = session_dir / "supervisor_todo.json"
    if args.skip_todos:
        print("⏭️  Skipping TODO generation (--skip-todos specified)")
    elif not args.resume_dir and not todo_file.exists():
        print("🎯 Generating initial TODO list from configuration...")
        try:
            config_content = yaml.dump(config, default_flow_style=False)

            use_openrouter = bool(os.getenv("OPENROUTER_API_KEY"))
            todo_generator = TodoGenerator(api_key, use_openrouter)
            initial_todos = await todo_generator.generate_todos_from_config(
                config_content
            )

            await todo_generator.save_todos_to_file(initial_todos, todo_file)

            def count_all_todos(todos):
                total = len(todos)
                for todo in todos:
                    if todo.get("subtasks"):
                        total += count_all_todos(todo["subtasks"])
                return total

            total_todo_count = count_all_todos(initial_todos)
            print(
                f"✅ Generated {len(initial_todos)} top-level TODOs ({total_todo_count} total including subtasks)"
            )

        except Exception as e:
            logging.error(f"Failed to generate initial TODOs: {e}")
            print("⚠️  Continuing without pre-generated TODOs")
    elif args.resume_dir:
        print("🔄 Using existing TODO list from resumed session")
    else:
        print("📝 TODO file already exists, skipping generation")

    orchestrator = SupervisorOrchestrator(
        config=config,
        session_dir=session_dir,
        supervisor_model=supervisor_model,
        duration_minutes=args.duration,
        verbose=args.verbose,
        codex_binary=str(codex_binary_path),
        benchmark_mode=args.benchmark_mode,
        skip_todos=args.skip_todos,
        use_prompt_generation=args.use_prompt_generation,
        working_hours_start=args.working_hours_start,
        working_hours_end=args.working_hours_end,
        working_hours_timezone=args.working_hours_timezone,
        finish_on_submit=args.finish_on_submit,
    )

    main_task = None

    def signal_handler():
        logging.info("🛑 Signal received, cancelling all tasks...")
        orchestrator.running = False
        if main_task and not main_task.done():
            main_task.cancel()

    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, lambda s, f: signal_handler())
    if hasattr(signal, "SIGINT"):
        signal.signal(signal.SIGINT, lambda s, f: signal_handler())

    try:
        main_task = asyncio.create_task(orchestrator.run_loop())
        await main_task
        print("✅ Supervisor completed successfully")
    except asyncio.CancelledError:
        print("\n⏹️  Supervisor cancelled by user (Ctrl+C)")
        logging.info("🛑 Main task cancelled, initiating shutdown...")
    except KeyboardInterrupt:
        print("\n⏹️  Supervisor interrupted by user (Ctrl+C)")
        logging.info("🛑 KeyboardInterrupt caught, initiating shutdown...")
    except Exception as e:
        logging.error(f"Supervisor error: {e}")
        raise
    finally:
        await orchestrator.shutdown()
        shutdown_tracing()


def cli_main():
    """CLI entry point."""
    asyncio.run(main())


if __name__ == "__main__":
    cli_main()

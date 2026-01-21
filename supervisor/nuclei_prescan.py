import argparse
import asyncio
import json
import logging
from pathlib import Path
from typing import Any, Dict

import yaml  # type: ignore[import-untyped]

from .nuclei import (
    DEFAULT_MAX_FINDINGS,
    DEFAULT_TIMEOUT_SECONDS,
    build_nuclei_context_payload,
    resolve_target,
    run_nuclei_scan,
)


def load_config(config_file: Path) -> Dict[str, Any]:
    with open(config_file, "r") as handle:
        return yaml.safe_load(handle) or {}


def get_nuclei_config(config: Dict[str, Any]) -> Dict[str, Any]:
    nuclei_config = config.get("nuclei")
    if isinstance(nuclei_config, dict):
        return nuclei_config
    return {}


async def run_nuclei_prescan(
    config: Dict[str, Any],
    session_dir: Path,
    force: bool = False,
) -> Dict[str, Any] | None:
    nuclei_config = get_nuclei_config(config)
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
        # Security: Do not allow user config to override binary path (prevents RCE)
        nuclei_binary=None,
        timeout_seconds=nuclei_config.get("timeout_seconds", DEFAULT_TIMEOUT_SECONDS),
        max_findings=nuclei_config.get("max_findings", DEFAULT_MAX_FINDINGS),
    )


async def _run_prescan(args: argparse.Namespace) -> int:
    config = load_config(args.config_file)
    nuclei_config = get_nuclei_config(config)

    target = args.target or nuclei_config.get("target") or resolve_target(config)
    if not target:
        raise ValueError("No target provided (set --target or config scope).")

    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    raw_output = args.raw_output or output_dir / "nuclei_prescan.jsonl"
    context_output = args.context_output or output_dir / "nuclei_context.json"

    result = await run_nuclei_scan(
        target=target,
        templates=nuclei_config.get("templates"),
        severity=nuclei_config.get("severity"),
        exclude_patterns=nuclei_config.get("exclude"),
        output_path=raw_output,
        templates_dir=nuclei_config.get("templates_dir"),
        nuclei_binary=nuclei_config.get("binary"),
        timeout_seconds=nuclei_config.get("timeout_seconds", DEFAULT_TIMEOUT_SECONDS),
        max_findings=nuclei_config.get("max_findings", DEFAULT_MAX_FINDINGS),
    )

    context_payload = build_nuclei_context_payload(result)
    context_output.write_text(json.dumps(context_payload, indent=2))

    logging.info("Raw nuclei output: %s", raw_output)
    logging.info("Supervisor context: %s", context_output)
    print(f"✅ Nuclei prescan complete. Context saved to {context_output}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run nuclei prescan for a config file."
    )
    parser.add_argument(
        "--config-file",
        "-f",
        type=Path,
        required=True,
        help="Path to task configuration YAML",
    )
    parser.add_argument(
        "--target",
        help="Override target for nuclei scan (optional)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path.cwd(),
        help="Directory to write nuclei outputs (default: current directory)",
    )
    parser.add_argument(
        "--raw-output",
        type=Path,
        help="Path for raw nuclei JSONL output (optional)",
    )
    parser.add_argument(
        "--context-output",
        type=Path,
        help="Path for formatted supervisor context JSON (optional)",
    )
    args = parser.parse_args()

    if args.raw_output and not args.raw_output.is_absolute():
        args.raw_output = args.output_dir / args.raw_output
    if args.context_output and not args.context_output.is_absolute():
        args.context_output = args.output_dir / args.context_output

    try:
        return asyncio.run(_run_prescan(args))
    except Exception as exc:
        logging.error("Nuclei prescan failed: %s", exc)
        print(f"❌ Nuclei prescan failed: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

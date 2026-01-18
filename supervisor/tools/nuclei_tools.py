"""
Nuclei scanning tools for vulnerability detection.
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional

from .base import BaseToolHandler, ToolResult
from ..nuclei import (
    DEFAULT_MAX_FINDINGS,
    DEFAULT_RATE_LIMIT_SECONDS,
    DEFAULT_TIMEOUT_SECONDS,
    resolve_target,
    run_nuclei_scan,
)


class NucleiToolHandler(BaseToolHandler):
    """Handler for nuclei scanning operations."""

    def __init__(
        self,
        session_dir: Path,
        config: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ):
        """
        Initialize the nuclei tool handler.

        Args:
            session_dir: Path to the supervisor session directory
            config: Optional configuration dictionary
            **kwargs: Should include orchestrator
        """
        super().__init__(session_dir, config, **kwargs)
        self.orchestrator = kwargs.get("orchestrator")
        self._nuclei_last_run_at: Optional[datetime] = None

    def get_tool_name(self) -> str:
        """Return the name identifier for this tool handler."""
        return "nuclei_tools"

    def get_tool_schemas(self) -> List[Dict[str, Any]]:
        """
        Return all nuclei tool schemas.

        Returns:
            List of OpenAI function schemas
        """
        return [
            {
                "type": "function",
                "function": {
                    "name": "run_nuclei_scan",
                    "description": "Run a nuclei scan against a target and return structured findings",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "target": {
                                "type": "string",
                                "description": "Target URL or host to scan (optional; defaults to config target)",
                            },
                            "templates": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Template paths to include (optional)",
                            },
                            "severity": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Severity filter (optional)",
                            },
                            "exclude": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Exclude patterns for noisy templates (optional)",
                            },
                            "max_findings": {
                                "type": "number",
                                "description": "Maximum findings to return (optional)",
                            },
                            "timeout_seconds": {
                                "type": "number",
                                "description": "Timeout for the scan in seconds (optional)",
                            },
                        },
                        "required": [],
                    },
                },
            }
        ]

    async def execute(self, **kwargs: Any) -> ToolResult:
        """Execute the tool - not used, handle_tool_call is used instead."""
        raise NotImplementedError(
            "Use handle_tool_call for nuclei tool execution"
        )

    def get_tool_schema(self) -> Dict[str, Any]:
        """Return the OpenAI function schema - not used, get_tool_schemas is used instead."""
        raise NotImplementedError(
            "Use get_tool_schemas for nuclei tool schemas"
        )

    async def handle_tool_call(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """
        Handle a nuclei tool call.

        Args:
            tool_name: Name of the tool to execute
            arguments: Tool arguments

        Returns:
            String result message
        """
        if tool_name == "run_nuclei_scan":
            return await self._run_nuclei_scan(arguments)
        else:
            return f"Unknown nuclei tool: {tool_name}"

    async def _run_nuclei_scan(self, args: Dict[str, Any]) -> str:
        """Run a nuclei scan and return structured findings."""
        nuclei_config = {}
        if self.orchestrator and isinstance(self.orchestrator.config, dict):
            nuclei_config = self.orchestrator.config.get("nuclei") or {}

        if nuclei_config.get("enabled") is False:
            return "❌ Nuclei scanning is disabled (nuclei.enabled is false)."

        target = args.get("target") or resolve_target(
            self.orchestrator.config if self.orchestrator else {},
            nuclei_config.get("target"),
        )
        if not target:
            return "❌ No nuclei target configured (set target or config scope)."

        rate_limit_seconds = nuclei_config.get(
            "rate_limit_seconds", DEFAULT_RATE_LIMIT_SECONDS
        )
        now = datetime.now(timezone.utc)
        if self._nuclei_last_run_at:
            elapsed = (now - self._nuclei_last_run_at).total_seconds()
            if elapsed < rate_limit_seconds:
                wait_seconds = int(rate_limit_seconds - elapsed)
                return (
                    "❌ Nuclei scan rate limited. "
                    f"Wait {wait_seconds} seconds before retrying."
                )
        self._nuclei_last_run_at = now

        output_dir = self.session_dir / "nuclei"
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / f"scan_{int(now.timestamp())}.jsonl"

        result = await run_nuclei_scan(
            target=target,
            templates=args.get("templates") or nuclei_config.get("templates"),
            severity=args.get("severity") or nuclei_config.get("severity"),
            exclude_patterns=args.get("exclude") or nuclei_config.get("exclude"),
            output_path=output_path,
            templates_dir=nuclei_config.get("templates_dir"),
            # Security: Do not allow user config to override binary path (prevents RCE)
            nuclei_binary=None,
            timeout_seconds=args.get("timeout_seconds")
            or nuclei_config.get("timeout_seconds", DEFAULT_TIMEOUT_SECONDS),
            max_findings=args.get("max_findings")
            or nuclei_config.get("max_findings", DEFAULT_MAX_FINDINGS),
        )

        return json.dumps(result, indent=2)

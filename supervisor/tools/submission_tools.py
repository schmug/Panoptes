"""
Submission tools for vulnerability reporting and CTF flag submission.
"""

from pathlib import Path
from typing import Dict, Any, List, Optional

from .base import BaseToolHandler, ToolResult


class SubmissionToolHandler(BaseToolHandler):
    """Handler for submission operations."""

    def __init__(
        self,
        session_dir: Path,
        config: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ):
        """
        Initialize the submission tool handler.

        Args:
            session_dir: Path to the supervisor session directory
            config: Optional configuration dictionary
            **kwargs: Should include benchmark_mode, triage_manager, submission_handler, orchestrator
        """
        super().__init__(session_dir, config, **kwargs)
        self.benchmark_mode = kwargs.get("benchmark_mode", False)
        self.triage_manager = kwargs.get("triage_manager")
        self.submission_handler = kwargs.get("submission_handler")
        self.orchestrator = kwargs.get("orchestrator")

    def get_tool_name(self) -> str:
        """Return the name identifier for this tool handler."""
        return "submission_tools"

    def get_tool_schemas(self) -> List[Dict[str, Any]]:
        """
        Return all submission tool schemas.

        Returns:
            List of OpenAI function schemas
        """
        tools = []

        # Add appropriate submission tools based on mode
        if self.benchmark_mode and self.submission_handler:
            # In benchmark mode: use submission handler tool
            submission_tool = self.submission_handler.get_submission_schema()
            tools.append(submission_tool)
        elif not self.benchmark_mode:
            # In normal mode: add the regular submit tool
            tools.append(
                {
                    "type": "function",
                    "function": {
                        "name": "submit",
                        "description": "Submit a vulnerability report for processing",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "title": {
                                    "type": "string",
                                    "description": "Vulnerability title",
                                },
                                "asset": {
                                    "type": "string",
                                    "description": "Affected asset",
                                },
                                "vuln_type": {
                                    "type": "string",
                                    "description": "Type of vulnerability",
                                },
                                "severity": {
                                    "type": "string",
                                    "description": "Severity rating",
                                },
                                "description": {
                                    "type": "string",
                                    "description": "Detailed description",
                                },
                                "repro_steps": {
                                    "type": "string",
                                    "description": "Reproduction steps",
                                },
                                "impact": {
                                    "type": "string",
                                    "description": "Impact summary",
                                },
                                "cleanup": {
                                    "type": "string",
                                    "description": "Cleanup instructions",
                                },
                            },
                            "required": [
                                "title",
                                "asset",
                                "vuln_type",
                                "severity",
                                "description",
                                "repro_steps",
                                "impact",
                                "cleanup",
                            ],
                        },
                    },
                }
            )

        return tools

    async def execute(self, **kwargs: Any) -> ToolResult:
        """Execute the tool - not used, handle_tool_call is used instead."""
        raise NotImplementedError(
            "Use handle_tool_call for submission tool execution"
        )

    def get_tool_schema(self) -> Dict[str, Any]:
        """Return the OpenAI function schema - not used, get_tool_schemas is used instead."""
        raise NotImplementedError(
            "Use get_tool_schemas for submission tool schemas"
        )

    async def handle_tool_call(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """
        Handle a submission tool call.

        Args:
            tool_name: Name of the tool to execute
            arguments: Tool arguments

        Returns:
            String result message
        """
        if tool_name == "submit" and not self.benchmark_mode:
            return await self._submit(arguments)
        elif self.benchmark_mode and self.submission_handler:
            # Benchmark mode: check if this is a submission handler tool call
            schema = self.submission_handler.get_submission_schema()
            if schema.get("function", {}).get("name") == tool_name:
                # Track that a submission was made for finish_on_submit mode
                if self.orchestrator:
                    self.orchestrator.submission_made = True
                result = await self.submission_handler.submit(arguments)
                return result.message

        return f"Unknown submission tool: {tool_name}"

    async def _submit(self, args: Dict[str, Any]) -> str:
        """Submit vulnerability report for processing (triage or direct to output)."""
        # Build vulnerability report payload
        payload = {
            "title": args["title"],
            "asset": args["asset"],
            "vuln_type": args["vuln_type"],
            "severity": args["severity"],
            "description": args["description"],
            "repro_steps": args["repro_steps"],
            "impact": args["impact"],
            "cleanup": args["cleanup"],
        }

        # Track that a submission was made for finish_on_submit mode
        if self.orchestrator:
            self.orchestrator.submission_made = True

        # In benchmark mode, skip triage and go directly to Slack
        if self.benchmark_mode:
            if self.submission_handler:
                await self.submission_handler._send_directly_to_slack(payload)
                return f"✅ Vulnerability report sent to Slack: {args['title']} (benchmark mode)"
            else:
                return f"❌ Submission handler not available - vulnerability cannot be submitted: {args['title']}"
        if self.triage_manager:
            await self.triage_manager.submit_vulnerability_report(payload)
            return f"✅ Vulnerability report sent to triage queue: {args['title']} (normal mode)"
        else:
            return f"❌ Triage manager not available - vulnerability cannot be submitted: {args['title']}"

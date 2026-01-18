"""
Web search tools for information retrieval.
"""

import logging
import os
from pathlib import Path
from typing import Dict, Any, List, Optional

from .base import BaseToolHandler, ToolResult


class WebSearchToolHandler(BaseToolHandler):
    """Handler for web search operations."""

    def __init__(
        self,
        session_dir: Path,
        config: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ):
        """
        Initialize the web search tool handler.

        Args:
            session_dir: Path to the supervisor session directory
            config: Optional configuration dictionary
            **kwargs: Should include orchestrator
        """
        super().__init__(session_dir, config, **kwargs)
        self.orchestrator = kwargs.get("orchestrator")

    def get_tool_name(self) -> str:
        """Return the name identifier for this tool handler."""
        return "web_search_tools"

    def get_tool_schemas(self) -> List[Dict[str, Any]]:
        """
        Return all web search tool schemas.

        Returns:
            List of OpenAI function schemas
        """
        return [
            {
                "type": "function",
                "function": {
                    "name": "web_search",
                    "description": "Search the web for current information and latest updates",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "Search query for web search",
                            }
                        },
                        "required": ["query"],
                    },
                },
            }
        ]

    async def execute(self, **kwargs: Any) -> ToolResult:
        """Execute the tool - not used, handle_tool_call is used instead."""
        raise NotImplementedError(
            "Use handle_tool_call for web search tool execution"
        )

    def get_tool_schema(self) -> Dict[str, Any]:
        """Return the OpenAI function schema - not used, get_tool_schemas is used instead."""
        raise NotImplementedError(
            "Use get_tool_schemas for web search tool schemas"
        )

    async def handle_tool_call(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """
        Handle a web search tool call.

        Args:
            tool_name: Name of the tool to execute
            arguments: Tool arguments

        Returns:
            String result message
        """
        if tool_name == "web_search":
            return await self._web_search(arguments)
        else:
            return f"Unknown web search tool: {tool_name}"

    def _get_tooling_config(self) -> Dict[str, Any]:
        """Get tooling configuration from orchestrator."""
        if self.orchestrator and isinstance(self.orchestrator.config, dict):
            tooling = self.orchestrator.config.get("tools")
            if isinstance(tooling, dict):
                return tooling
        return {}

    def _resolve_openai_api_key(self) -> Optional[str]:
        """Resolve OpenAI API key from environment or settings."""
        env_key = os.getenv("OPENAI_API_KEY")
        if env_key:
            return env_key
        try:
            from ..api.settings import settings_store
        except Exception:
            return None
        settings = settings_store.load()
        return settings.api_keys.openai_key or None

    def _web_search_enabled(self) -> bool:
        """Check if web search is enabled in configuration."""
        tooling = self._get_tooling_config()
        if not tooling:
            return True
        value = tooling.get("web_search", True)
        if isinstance(value, dict):
            return bool(value.get("enabled", True))
        return bool(value)

    async def _web_search(self, args: Dict[str, Any]) -> str:
        """Search the web using OpenAI's built-in web search tool."""
        query = args["query"]

        instructions = """You are a helpful assistant that can search the web for information. Your job is twofold:
1. You will be given a query. You must find the top 10 most relevant results from the web, and provide their titles and URLs. These will be used by another model that can `curl` these URLs to get the content.
2. You should ALSO provide a synthethis of the results, summarizing the most important information from each result.

Here is the query:
{query}
"""

        try:
            # Import here to avoid circular imports
            from openai import OpenAI

            if not self._web_search_enabled():
                logging.info("Web search disabled via configuration")
                return "❌ Web search disabled by configuration."

            api_key = self._resolve_openai_api_key()
            if not api_key:
                logging.warning("Web search unavailable: OpenAI API key not configured")
                return (
                    "❌ Web search unavailable: OpenAI API key not configured. "
                    "Set OPENAI_API_KEY or configure it in the dashboard settings."
                )

            # Create OpenAI client for responses API
            client = OpenAI(api_key=api_key)

            logging.info(f"🔍 Performing web search: {query}")

            # Use OpenAI's responses API with web search
            response = client.responses.create(
                model="gpt-5",
                tools=[{"type": "web_search_preview"}],
                input=instructions.format(query=query),
            )

            # Extract the search results from the response
            if hasattr(response, "output_text") and response.output_text:
                search_results = response.output_text
                logging.info("✅ Web search completed successfully")
                return f"🔍 Web search results for '{query}':\n\n{search_results}"
            else:
                logging.warning("⚠️ Web search returned empty results")
                return f"❌ Web search for '{query}' returned no results"

        except Exception as e:
            logging.error(f"❌ Web search failed: {e}")
            return f"❌ Web search failed: {str(e)}"

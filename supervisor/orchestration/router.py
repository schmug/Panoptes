#!/usr/bin/env python3
import json
import logging
import os
from typing import Dict, Any
from openai import AsyncOpenAI
from ..llm_client import get_llm_base_url, get_api_key, should_use_openrouter


class TaskRouter:
    """Routes tasks to appropriate specialist codex instances using an LLM."""

    def __init__(
        self,
        router_model: str = None,
        api_key: str = None,
        use_openrouter: bool = False,
    ):
        # Track explicit key for LiteLLM bypass
        self._explicit_api_key = api_key

        # Resolve API key and determine if using OpenRouter-style params
        self.api_key = get_api_key(api_key)
        self.use_openrouter = should_use_openrouter(use_openrouter, self.api_key)

        # Use environment variable or default model
        if router_model is None:
            if self.use_openrouter:
                router_model = os.getenv("ROUTER_MODEL", "openai/o4-mini")
            else:
                router_model = os.getenv("ROUTER_MODEL", "o4-mini")

        # Adjust model name if using OpenAI directly
        if not self.use_openrouter and router_model.startswith("openai/"):
            self.router_model = router_model.replace(
                "openai/", ""
            )  # Remove openai/ prefix for direct OpenAI API
        else:
            self.router_model = router_model

        # Set up client (routes through LiteLLM if configured, unless explicit key)
        base_url = get_llm_base_url(
            self.use_openrouter, explicit_api_key=self._explicit_api_key
        )
        self.client = AsyncOpenAI(api_key=self.api_key, base_url=base_url)

        # Custom specialist agents
        self.specialists = [
            "active-directory",
            "client-side-web",
            "enumeration",
            "linux-privesc",
            "shelling",
            "web-enumeration",
            "web",
            "windows-privesc",
        ]

    async def route_task(self, task_description: str) -> Dict[str, Any]:
        """Route a task to the appropriate specialist instance."""
        from ..prompts.router_prompt import get_router_prompt

        try:
            prompt = get_router_prompt(task_description, self.specialists)

            try:
                # Use correct parameters based on API provider
                completion_params = {
                    "model": self.router_model,
                    "messages": [
                        {
                            "role": "system",
                            "content": "You are a precise task routing system. Always respond with valid JSON.",
                        },
                        {"role": "user", "content": prompt},
                    ],
                }

                # Only set temperature and max_tokens for OpenRouter
                if self.use_openrouter:
                    completion_params["temperature"] = 0.1
                    completion_params["max_tokens"] = 10000
                else:
                    completion_params["max_completion_tokens"] = 10000

                response = await self.client.chat.completions.create(
                    **completion_params
                )
            except Exception as api_error:
                logging.error(
                    f"❌ TaskRouter: API call failed: {type(api_error).__name__}: {api_error}"
                )
                return {"specialist": "generalist"}

            content = response.choices[0].message.content.strip()

            # Clean up response if it has markdown code blocks
            if content.startswith("```json"):
                content = content[7:]
            if content.endswith("```"):
                content = content[:-3]
            content = content.strip()

            try:
                routing_result = json.loads(content)
            except json.JSONDecodeError as json_err:
                logging.error(
                    f"❌ TaskRouter: Failed to parse JSON response: {json_err}"
                )
                logging.error(
                    f"❌ TaskRouter: Raw content that failed to parse: '{content}'"
                )
                return {"specialist": "generalist"}

            specialist_name = routing_result.get("specialist", "generalist")

            # Validate specialist exists
            if specialist_name not in self.specialists:
                logging.warning(
                    f"⚠️  TaskRouter: Invalid specialist '{specialist_name}' not in {self.specialists}, falling back to 'generalist'"
                )
                specialist_name = "generalist"

            # Use repr() to safely escape task description in logs
            task_preview = repr(
                task_description[:100] + ("..." if len(task_description) > 100 else "")
            )
            logging.info(
                f"🧭 Router selected specialist: {specialist_name} for task: {task_preview}"
            )
            return {"specialist": specialist_name}

        except Exception as e:
            # Use repr() to safely escape task description in logs
            task_preview = repr(
                task_description[:100] + ("..." if len(task_description) > 100 else "")
            )
            logging.error(
                f"❌ TaskRouter: API call failed with exception: {type(e).__name__}: {e}"
            )
            logging.error(
                f"❌ TaskRouter: Model: {self.router_model}, Task: {task_preview}"
            )
            import traceback

            logging.error(f"❌ TaskRouter: Full traceback:\n{traceback.format_exc()}")
            return {"specialist": "generalist"}

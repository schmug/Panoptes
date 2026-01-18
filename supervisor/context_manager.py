#!/usr/bin/env python3
"""Context management utilities for the supervisor system."""

import logging
import os
from functools import lru_cache
from typing import Any, Dict, List, Optional, Set

import tiktoken
from openai import AsyncOpenAI

from .llm_client import create_llm_client, get_api_key, should_use_openrouter
from .llm_logging import LLMCallMetrics, get_llm_logger
from .prompts.summarization_prompt import get_summarization_prompt


class ContextManager:
    """Manages conversation context and token limits for the supervisor."""

    def __init__(
        self,
        max_tokens: int = 200_000,
        buffer_tokens: int = 15_000,
        summarization_model: Optional[str] = None,
        api_key: Optional[str] = None,
        use_openrouter: bool = False,
        provider: Optional[str] = None,
        base_url: Optional[str] = None,
    ) -> None:
        self.max_tokens: int = max_tokens
        self.buffer_tokens: int = buffer_tokens

        # Track if API key was explicitly provided (for LiteLLM bypass logic)
        self._explicit_api_key: Optional[str] = api_key

        # Resolve API key and determine if using OpenRouter-style params
        self.api_key: Optional[str] = get_api_key(api_key)
        self.use_openrouter: bool = should_use_openrouter(
            use_openrouter, self.api_key, provider=provider
        )

        # Use environment variable if set, otherwise choose default based on API provider
        env_model = os.getenv("SUMMARIZATION_MODEL")
        if env_model:
            self.summarization_model: str = env_model
        elif summarization_model:
            self.summarization_model = summarization_model
        else:
            # Default model based on which API is being used
            if self.use_openrouter:
                self.summarization_model = "openai/o4-mini"  # OpenRouter format
            else:
                self.summarization_model = "o4-mini"  # OpenAI direct format

        self.tokenizer: tiktoken.Encoding
        try:
            self.tokenizer = tiktoken.get_encoding("o200k_base")
        except KeyError:
            self.tokenizer = tiktoken.get_encoding("cl100k_base")

        # Set up OpenAI client (routes through LiteLLM if configured)
        self.client: AsyncOpenAI
        self.client, self.use_openrouter = create_llm_client(
            api_key=self.api_key,
            use_openrouter=self.use_openrouter,
            provider=provider,
            base_url_override=base_url,
        )

        logging.info(
            f"🧠 ContextManager initialized: {max_tokens:,} max tokens, {buffer_tokens:,} buffer (triggers at {max_tokens - buffer_tokens:,})"
        )

    @lru_cache(maxsize=4096)
    def _get_token_count(self, text: str) -> int:
        """Get token count for a text string with caching."""
        return len(self.tokenizer.encode(text))

    def count_tokens(self, messages: List[Dict[str, Any]]) -> int:
        """Count tokens in a list of messages."""
        total_tokens = 0
        get_token_count = self._get_token_count  # Local lookup

        for message in messages:
            # Optimize role access
            role = message.get("role")
            if role:
                total_tokens += get_token_count(str(role))

            # Optimize content handling
            content = message.get("content")
            if content:
                if isinstance(content, str):
                    total_tokens += get_token_count(content)
                elif isinstance(content, list):
                    # List comprehension is faster
                    text_parts = [
                        block.get("text", "")
                        for block in content
                        if isinstance(block, dict) and block.get("type") == "text"
                    ]
                    if text_parts:
                        # Only join if there are parts
                        total_tokens += get_token_count("\n".join(text_parts))

            # Optimize tool_calls
            tool_calls = message.get("tool_calls")
            if tool_calls:
                for tool_call in tool_calls:
                    function = tool_call.get("function")
                    if function:
                        name = function.get("name")
                        if name:
                            total_tokens += get_token_count(str(name))
                        args = function.get("arguments")
                        if args:
                            total_tokens += get_token_count(str(args))

            # Optimize tool_call_id
            tool_id = message.get("tool_call_id")
            if tool_id:
                total_tokens += get_token_count(str(tool_id))

        return total_tokens

    def should_summarize(self, messages: List[Dict[str, Any]]) -> bool:
        """Check if conversation should be summarized due to token limit."""
        token_count = self.count_tokens(messages)
        return token_count >= (self.max_tokens - self.buffer_tokens)

    async def summarize_conversation(
        self, messages: List[Dict[str, Any]], preserve_recent: int = 20
    ) -> List[Dict[str, Any]]:
        """Summarize conversation history while preserving system, initial user, and recent messages."""
        if (
            len(messages) <= preserve_recent + 2
        ):  # +2 for system message and initial user message
            return messages

        system_message: Optional[Dict[str, Any]] = (
            messages[0] if messages and messages[0]["role"] == "system" else None
        )
        initial_user_message: Optional[Dict[str, Any]] = None
        initial_user_idx: int = 0  # Default if no user message found

        for i, msg in enumerate(messages[1:], 1):
            if msg.get("role") == "user":
                initial_user_message = msg
                initial_user_idx = i
                break

        recent_messages: List[Dict[str, Any]] = messages[-preserve_recent:]

        start_idx: int = (
            initial_user_idx + 1
            if initial_user_message
            else (1 if system_message else 0)
        )
        messages_to_summarize: List[Dict[str, Any]] = (
            messages[start_idx:-preserve_recent]
            if preserve_recent > 0
            else messages[start_idx:]
        )

        if initial_user_message and initial_user_message in recent_messages:
            initial_user_message = None  # Don't duplicate it

        if not messages_to_summarize:
            return messages

        context_text: str = self._format_messages_for_summary(messages_to_summarize)

        original_tokens: int = self.count_tokens(messages)
        logging.info(
            f"🔄 Context too long ({original_tokens:,} tokens), summarizing..."
        )

        summary_content: str = await self._get_summary(context_text)

        new_messages: List[Dict[str, Any]] = []

        if system_message:
            new_messages.append(system_message)

        if initial_user_message:
            new_messages.append(initial_user_message)

        new_messages.append({"role": "user", "content": summary_content})

        # Fix orphaned tool messages before extending
        validated_recent_messages: List[Dict[str, Any]] = (
            self._validate_tool_message_structure(recent_messages)
        )
        new_messages.extend(validated_recent_messages)

        new_tokens: int = self.count_tokens(new_messages)
        logging.info(
            f"✅ Context summarized from {original_tokens:,} to {new_tokens:,} tokens"
        )

        return new_messages

    def _validate_tool_message_structure(
        self, messages: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Validate and fix tool message structure to ensure all tool messages
        have corresponding tool_calls in the message sequence.

        Removes orphaned tool messages that don't have a preceding assistant
        message with matching tool_calls.
        """
        if not messages:
            return messages

        validated: List[Dict[str, Any]] = []
        tool_call_ids: Set[Any] = set()

        for msg in messages:
            role = msg.get("role")

            if role == "assistant" and "tool_calls" in msg:
                # Track tool call IDs from this assistant message
                for tool_call in msg.get("tool_calls", []):
                    tool_call_ids.add(tool_call.get("id"))
                validated.append(msg)

            elif role == "tool":
                # Only include tool message if its tool_call_id is in our tracked set
                tool_call_id = msg.get("tool_call_id")
                if tool_call_id in tool_call_ids:
                    validated.append(msg)
                else:
                    # Log the orphaned tool message for debugging
                    logging.warning(
                        f"🔧 Removed orphaned tool message with ID: {tool_call_id}"
                    )

            else:
                # Include all other message types (user, assistant without tool_calls, etc.)
                validated.append(msg)

        return validated

    def _format_messages_for_summary(self, messages: List[Dict[str, Any]]) -> str:
        """Format messages for summarization prompt."""
        formatted_lines: List[str] = []

        for msg in messages:
            role = msg.get("role", "unknown")
            content = msg.get("content", "")

            if role == "user":
                formatted_lines.append(f"USER: {content}")
            elif role == "assistant":
                formatted_lines.append(f"ASSISTANT: {content}")

                if "tool_calls" in msg:
                    for tool_call in msg["tool_calls"]:
                        func_name = tool_call.get("function", {}).get("name", "")
                        func_args = tool_call.get("function", {}).get("arguments", "")
                        formatted_lines.append(f"  TOOL_CALL: {func_name}({func_args})")
            elif role == "tool":
                tool_id = msg.get("tool_call_id", "unknown")
                formatted_lines.append(f"TOOL_RESULT[{tool_id}]: {content}")

        return "\n".join(formatted_lines)

    async def _get_summary(self, context: str) -> str:
        """Get conversation summary from LLM."""
        summary_prompt: str = get_summarization_prompt(context)
        llm_log = get_llm_logger()
        metrics: Optional[LLMCallMetrics] = None

        try:
            # Use correct parameters based on API provider
            completion_params: Dict[str, Any] = {
                "model": self.summarization_model,
                "messages": [{"role": "user", "content": summary_prompt}],
            }

            # Only set temperature and max_tokens for OpenRouter
            if self.use_openrouter:
                completion_params["temperature"] = 0.1
                completion_params["max_tokens"] = 10000
            else:
                completion_params["max_completion_tokens"] = 10000

            # Log summarization request
            metrics = llm_log.log_request_start(
                model=self.summarization_model,
                messages=[{"role": "user", "content": summary_prompt}],
            )

            response = await self.client.chat.completions.create(**completion_params)

            # Log completion and record cost
            usage: Optional[Dict[str, int]] = None
            if hasattr(response, "usage") and response.usage:
                usage = {
                    "prompt_tokens": response.usage.prompt_tokens or 0,
                    "completion_tokens": response.usage.completion_tokens or 0,
                    "total_tokens": response.usage.total_tokens or 0,
                }
            await llm_log.log_request_complete_async(
                metrics, response, usage, source="summarization"
            )
            llm_log.log_model_decision(
                "context_summarization",
                {"original_context_words": len(context.split())},
            )

            return response.choices[0].message.content or "Summary generation failed"

        except Exception as e:
            logging.error(
                f"❌ ContextManager: Summarization failed: {type(e).__name__}: {e}"
            )
            # Log error to LLM debug log (only if metrics was initialized)
            if metrics is not None:
                llm_log.log_request_error(metrics, e)
            return f"## Session Summary\nPrevious conversation context has been truncated due to length. {len(context.split())} words of supervisor activity occurred before this point."

    def get_context_stats(self, messages: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Get context statistics for monitoring."""
        token_count = self.count_tokens(messages)
        return {
            "total_messages": len(messages),
            "total_tokens": token_count,
            "max_tokens": self.max_tokens,
            "buffer_remaining": max(
                0, self.max_tokens - self.buffer_tokens - token_count
            ),
            "should_summarize": self.should_summarize(messages),
            "utilization_percent": round((token_count / self.max_tokens) * 100, 1),
        }

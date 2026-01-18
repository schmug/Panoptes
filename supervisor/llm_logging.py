"""LLM debug logging utilities for ARTEMIS supervisor.

This module provides structured logging for LLM interactions with configurable
verbosity levels to help diagnose issues with model behavior, tool calls,
and decision-making.

Log Levels:
- Level 1 (basic): Session start/stop, instance spawn, errors
- Level 2 (verbose): Tool call args, token counts, model decisions
- Level 3 (debug): Full LLM payloads, system prompts, latency

Environment Variables:
- LLM_LOG_LEVEL: Set to 1, 2, or 3 (default: 1)
- LLM_LOG_REDACT_KEYS: Set to "true" to redact API keys (default: true)
- LLM_LOG_FORMAT: Set to "json" or "text" (default: json)
"""

from __future__ import annotations

import json
import logging
import os
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import IntEnum
from pathlib import Path
from typing import Any, Dict, List, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from .cost_tracking import CostTracker

# Create a dedicated logger for LLM operations
llm_logger = logging.getLogger("llm_debug")


class LogLevel(IntEnum):
    """LLM logging verbosity levels."""

    BASIC = 1  # Session start/stop, instance spawn, errors
    VERBOSE = 2  # Tool call args, token counts, model decisions
    DEBUG = 3  # Full LLM payloads, system prompts, latency


@dataclass
class LLMLogConfig:
    """Configuration for LLM logging."""

    level: LogLevel = LogLevel.BASIC
    redact_keys: bool = True
    format: str = "json"
    output_file: Optional[Path] = None

    @classmethod
    def from_env(cls) -> "LLMLogConfig":
        """Create config from environment variables."""
        level_str = os.getenv("LLM_LOG_LEVEL", "1")
        try:
            level = LogLevel(int(level_str))
        except (ValueError, TypeError):
            level = LogLevel.BASIC

        redact_keys = os.getenv("LLM_LOG_REDACT_KEYS", "true").lower() == "true"
        log_format = os.getenv("LLM_LOG_FORMAT", "json")

        return cls(level=level, redact_keys=redact_keys, format=log_format)


@dataclass
class LLMCallMetrics:
    """Metrics for a single LLM call."""

    start_time: float = field(default_factory=time.time)
    end_time: Optional[float] = None
    model: str = ""
    provider: str = ""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    has_tool_calls: bool = False
    tool_names: List[str] = field(default_factory=list)
    success: bool = True
    error: Optional[str] = None

    @property
    def latency_ms(self) -> float:
        """Calculate latency in milliseconds."""
        if self.end_time is None:
            return 0.0
        return (self.end_time - self.start_time) * 1000

    def complete(self, success: bool = True, error: Optional[str] = None) -> None:
        """Mark the call as complete."""
        self.end_time = time.time()
        self.success = success
        self.error = error


# API key patterns to redact
# Bolt optimization: Combined patterns into one regex for performance (3 passes -> 1 pass)
API_KEY_PATTERNS = [
    re.compile(r"(sk-(?:or-|ant-)?[a-zA-Z0-9]{20,})", re.IGNORECASE),
]

# Fields that commonly contain sensitive data
SENSITIVE_FIELDS = {"api_key", "authorization", "x-api-key", "bearer"}


def redact_sensitive_data(data: Any, config: LLMLogConfig) -> Any:
    """Redact sensitive data from log output."""
    if not config.redact_keys:
        return data

    if isinstance(data, str):
        result_str = data
        for pattern in API_KEY_PATTERNS:
            result_str = pattern.sub(
                lambda m: m.group(1)[:8] + "..." + "[REDACTED]", result_str
            )
        return result_str

    if isinstance(data, dict):
        result_dict: Dict[str, Any] = {}
        for key, value in data.items():
            if key.lower() in SENSITIVE_FIELDS:
                result_dict[key] = "[REDACTED]"
            else:
                result_dict[key] = redact_sensitive_data(value, config)
        return result_dict

    if isinstance(data, list):
        return [redact_sensitive_data(item, config) for item in data]

    return data


class LLMLogger:
    """Logger for LLM interactions with configurable verbosity."""

    def __init__(self, config: Optional[LLMLogConfig] = None) -> None:
        self.config: LLMLogConfig = config or LLMLogConfig.from_env()
        self._setup_logger()
        self._cost_tracker: Optional[CostTracker] = None

    def set_cost_tracker(self, cost_tracker: "CostTracker") -> None:
        """Set the cost tracker for recording LLM call costs."""
        self._cost_tracker = cost_tracker

    def _setup_logger(self) -> None:
        """Configure the LLM debug logger."""
        llm_logger.setLevel(logging.DEBUG)

        # Remove existing handlers
        llm_logger.handlers = []

        # Create formatter based on config
        if self.config.format == "json":
            formatter = logging.Formatter("%(message)s")
        else:
            formatter = logging.Formatter(
                "%(asctime)s - LLM_DEBUG - %(levelname)s - %(message)s"
            )

        # Add stream handler
        handler = logging.StreamHandler()
        handler.setFormatter(formatter)
        llm_logger.addHandler(handler)

        # Add file handler if output file specified
        if self.config.output_file:
            file_handler = logging.FileHandler(self.config.output_file)
            file_handler.setFormatter(formatter)
            llm_logger.addHandler(file_handler)

    def set_output_file(self, path: Path) -> None:
        """Set the output file for LLM logs."""
        self.config.output_file = path
        self._setup_logger()

    def _format_log(self, event_type: str, data: Dict[str, Any]) -> str:
        """Format log entry."""
        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event": event_type,
            **data,
        }

        if self.config.format == "json":
            return json.dumps(log_entry, default=str)
        else:
            return f"[{event_type}] {json.dumps(data, default=str)}"

    def _should_log(self, min_level: LogLevel) -> bool:
        """Check if logging is enabled for the given level."""
        return self.config.level >= min_level

    def log_request_start(
        self,
        model: str,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        **kwargs: Any,
    ) -> LLMCallMetrics:
        """Log the start of an LLM request."""
        metrics = LLMCallMetrics(model=model)

        if self._should_log(LogLevel.BASIC):
            data: Dict[str, Any] = {
                "model": model,
                "message_count": len(messages),
            }

            if self._should_log(LogLevel.VERBOSE):
                data["has_tools"] = tools is not None
                data["tool_count"] = len(tools) if tools else 0

                # Include token estimate if available
                if "estimated_tokens" in kwargs:
                    data["estimated_tokens"] = kwargs["estimated_tokens"]

            if self._should_log(LogLevel.DEBUG):
                # Full payload at debug level
                data["messages"] = redact_sensitive_data(messages, self.config)
                if tools:
                    data["tools"] = [
                        t.get("function", {}).get("name", "unknown") for t in tools
                    ]
                data["params"] = redact_sensitive_data(kwargs, self.config)

            llm_logger.info(self._format_log("llm_request_start", data))

        return metrics

    async def log_request_complete_async(
        self,
        metrics: LLMCallMetrics,
        response: Any,
        usage: Optional[Dict[str, int]] = None,
        source: str = "supervisor",
        instance_id: Optional[str] = None,
        response_cost: Optional[float] = None,
    ) -> None:
        """Log completion of an LLM request and record cost (async version)."""
        self._log_request_complete_internal(metrics, response, usage)

        # Record cost asynchronously
        if self._cost_tracker and usage:
            await self._cost_tracker.record_call(
                model=metrics.model,
                prompt_tokens=usage.get("prompt_tokens", 0),
                completion_tokens=usage.get("completion_tokens", 0),
                source=source,
                instance_id=instance_id,
                latency_ms=metrics.latency_ms,
                response_cost=response_cost,
            )

    def log_request_complete(
        self,
        metrics: LLMCallMetrics,
        response: Any,
        usage: Optional[Dict[str, int]] = None,
    ) -> None:
        """Log completion of an LLM request (sync version, no cost tracking)."""
        self._log_request_complete_internal(metrics, response, usage)

    def _log_request_complete_internal(
        self,
        metrics: LLMCallMetrics,
        response: Any,
        usage: Optional[Dict[str, int]] = None,
    ) -> None:
        """Internal method to log LLM request completion."""
        metrics.complete(success=True)

        if usage:
            metrics.prompt_tokens = usage.get("prompt_tokens", 0)
            metrics.completion_tokens = usage.get("completion_tokens", 0)
            metrics.total_tokens = usage.get("total_tokens", 0)

        if self._should_log(LogLevel.BASIC):
            data: Dict[str, Any] = {
                "model": metrics.model,
                "success": True,
                "latency_ms": round(metrics.latency_ms, 2),
            }

            if self._should_log(LogLevel.VERBOSE):
                data["prompt_tokens"] = metrics.prompt_tokens
                data["completion_tokens"] = metrics.completion_tokens
                data["total_tokens"] = metrics.total_tokens
                data["has_tool_calls"] = metrics.has_tool_calls
                if metrics.tool_names:
                    data["tool_names"] = metrics.tool_names

            if self._should_log(LogLevel.DEBUG):
                # Include response content at debug level
                if hasattr(response, "choices") and response.choices:
                    choice = response.choices[0]
                    if hasattr(choice, "message"):
                        msg = choice.message
                        content = getattr(msg, "content", None)
                        if content:
                            # Truncate very long responses
                            max_len = 2000
                            if len(content) > max_len:
                                data["response_content"] = content[:max_len] + "..."
                            else:
                                data["response_content"] = content

            llm_logger.info(self._format_log("llm_request_complete", data))

    def log_request_error(self, metrics: LLMCallMetrics, error: Exception) -> None:
        """Log an error during LLM request."""
        metrics.complete(success=False, error=str(error))

        data: Dict[str, Any] = {
            "model": metrics.model,
            "success": False,
            "error_type": type(error).__name__,
            "error_message": str(error),
            "latency_ms": round(metrics.latency_ms, 2),
        }

        llm_logger.error(self._format_log("llm_request_error", data))

    def log_tool_call(
        self, tool_name: str, arguments: Dict[str, Any], result: Optional[str] = None
    ) -> None:
        """Log a tool call."""
        if not self._should_log(LogLevel.VERBOSE):
            return

        data: Dict[str, Any] = {"tool_name": tool_name}

        if self._should_log(LogLevel.VERBOSE):
            # Redact any sensitive data in arguments
            data["arguments"] = redact_sensitive_data(arguments, self.config)

        if self._should_log(LogLevel.DEBUG) and result is not None:
            # Truncate very long results
            max_len = 2000
            if len(result) > max_len:
                data["result"] = result[:max_len] + "..."
            else:
                data["result"] = result

        llm_logger.info(self._format_log("tool_call", data))

    def log_model_decision(self, decision_type: str, details: Dict[str, Any]) -> None:
        """Log a model decision or state change."""
        if not self._should_log(LogLevel.VERBOSE):
            return

        data = {"decision_type": decision_type, **details}
        llm_logger.info(self._format_log("model_decision", data))

    def log_session_event(self, event_type: str, details: Dict[str, Any]) -> None:
        """Log a session-level event (always logged at BASIC level)."""
        if not self._should_log(LogLevel.BASIC):
            return

        data = {"session_event": event_type, **details}
        llm_logger.info(self._format_log("session_event", data))

    def log_context_summary(
        self,
        total_tokens: int,
        max_tokens: int,
        message_count: int,
        summarized: bool = False,
    ) -> None:
        """Log context window state."""
        if not self._should_log(LogLevel.VERBOSE):
            return

        data = {
            "total_tokens": total_tokens,
            "max_tokens": max_tokens,
            "utilization_pct": round(total_tokens / max_tokens * 100, 1),
            "message_count": message_count,
            "summarized": summarized,
        }
        llm_logger.info(self._format_log("context_state", data))

    def log_system_prompt(self, prompt: str, prompt_type: str = "main") -> None:
        """Log system prompt (only at DEBUG level)."""
        if not self._should_log(LogLevel.DEBUG):
            return

        # Truncate if very long
        max_len = 5000
        if len(prompt) > max_len:
            prompt_data = (
                prompt[:max_len] + f"... [truncated, total: {len(prompt)} chars]"
            )
        else:
            prompt_data = prompt

        data = {
            "prompt_type": prompt_type,
            "char_count": len(prompt),
            "content": prompt_data,
        }
        llm_logger.info(self._format_log("system_prompt", data))


# Global logger instance
_llm_logger: Optional[LLMLogger] = None


def get_llm_logger() -> LLMLogger:
    """Get the global LLM logger instance."""
    global _llm_logger
    if _llm_logger is None:
        _llm_logger = LLMLogger()
    return _llm_logger


def init_llm_logging(
    session_dir: Optional[Path] = None, config: Optional[LLMLogConfig] = None
) -> LLMLogger:
    """Initialize LLM logging for a session."""
    global _llm_logger

    if config is None:
        config = LLMLogConfig.from_env()

    if session_dir:
        config.output_file = session_dir / "llm_debug.log"

    _llm_logger = LLMLogger(config)
    return _llm_logger

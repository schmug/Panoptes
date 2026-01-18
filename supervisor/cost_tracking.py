"""Cost tracking utilities for ARTEMIS supervisor.

This module provides:
- Model pricing database with OpenRouter pricing
- Cost calculation from token usage
- Cost aggregation per instance and session
- Cost data persistence to session_costs.json
"""

import json
import logging
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import aiofiles
import os

logger = logging.getLogger(__name__)

# Default model pricing ($ per 1K tokens)
# These are approximate OpenRouter prices as of late 2024
# OpenRouter provides actual cost in x-litellm-response-cost header when available
DEFAULT_MODEL_PRICING: Dict[str, Dict[str, float]] = {
    # OpenAI models
    "openai/o3": {"input": 0.010, "output": 0.040},
    "openai/o3-mini": {"input": 0.001, "output": 0.004},
    "openai/o4-mini": {"input": 0.001, "output": 0.004},
    "openai/gpt-4o": {"input": 0.0025, "output": 0.010},
    "openai/gpt-4o-mini": {"input": 0.00015, "output": 0.0006},
    "openai/gpt-4-turbo": {"input": 0.010, "output": 0.030},
    "openai/gpt-4": {"input": 0.030, "output": 0.060},
    "openai/gpt-3.5-turbo": {"input": 0.0005, "output": 0.0015},
    # Direct OpenAI format (without provider prefix)
    "o3": {"input": 0.010, "output": 0.040},
    "o3-mini": {"input": 0.001, "output": 0.004},
    "o4-mini": {"input": 0.001, "output": 0.004},
    "gpt-4o": {"input": 0.0025, "output": 0.010},
    "gpt-4o-mini": {"input": 0.00015, "output": 0.0006},
    "gpt-4-turbo": {"input": 0.010, "output": 0.030},
    "gpt-4": {"input": 0.030, "output": 0.060},
    "gpt-3.5-turbo": {"input": 0.0005, "output": 0.0015},
    # Anthropic models
    "anthropic/claude-opus-4": {"input": 0.015, "output": 0.075},
    "anthropic/claude-sonnet-4": {"input": 0.003, "output": 0.015},
    "anthropic/claude-3.5-sonnet": {"input": 0.003, "output": 0.015},
    "anthropic/claude-3-opus": {"input": 0.015, "output": 0.075},
    "anthropic/claude-3-sonnet": {"input": 0.003, "output": 0.015},
    "anthropic/claude-3-haiku": {"input": 0.00025, "output": 0.00125},
    # Google models
    "google/gemini-2.5-pro": {"input": 0.00125, "output": 0.005},
    "google/gemini-2.0-flash": {"input": 0.0001, "output": 0.0004},
    "google/gemini-pro": {"input": 0.00025, "output": 0.0005},
    # Meta models
    "meta-llama/llama-3.1-405b": {"input": 0.003, "output": 0.003},
    "meta-llama/llama-3.1-70b": {"input": 0.00035, "output": 0.0004},
    "meta-llama/llama-3.1-8b": {"input": 0.00005, "output": 0.00005},
    # Mistral models
    "mistralai/mistral-large": {"input": 0.002, "output": 0.006},
    "mistralai/mistral-medium": {"input": 0.00275, "output": 0.0081},
    "mistralai/mistral-small": {"input": 0.0002, "output": 0.0006},
    # Local/free models (Ollama)
    "ollama/*": {"input": 0.0, "output": 0.0},
}

# Default pricing for unknown models (conservative estimate)
DEFAULT_UNKNOWN_PRICING = {"input": 0.005, "output": 0.015}


@dataclass
class LLMCallCost:
    """Cost data for a single LLM call."""

    timestamp: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    input_cost: float
    output_cost: float
    total_cost: float
    source: str  # "supervisor", "summarization", "triage", "instance"
    instance_id: Optional[str] = None
    latency_ms: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return asdict(self)


@dataclass
class SessionCostData:
    """Aggregated cost data for a session."""

    session_id: str
    total_cost: float = 0.0
    total_prompt_tokens: int = 0
    total_completion_tokens: int = 0
    total_tokens: int = 0
    call_count: int = 0
    costs_by_source: Dict[str, float] = field(default_factory=dict)
    costs_by_instance: Dict[str, float] = field(default_factory=dict)
    costs_by_model: Dict[str, float] = field(default_factory=dict)
    calls: List[Dict[str, Any]] = field(default_factory=list)
    created_at: str = ""
    last_updated: str = ""

    def __post_init__(self) -> None:
        if not self.created_at:
            self.created_at = datetime.now(timezone.utc).isoformat()
        if not self.last_updated:
            self.last_updated = datetime.now(timezone.utc).isoformat()

    def add_call(self, call: LLMCallCost) -> None:
        """Add a call to the session cost data."""
        self.total_cost += call.total_cost
        self.total_prompt_tokens += call.prompt_tokens
        self.total_completion_tokens += call.completion_tokens
        self.total_tokens += call.total_tokens
        self.call_count += 1

        # Aggregate by source
        self.costs_by_source[call.source] = (
            self.costs_by_source.get(call.source, 0.0) + call.total_cost
        )

        # Aggregate by instance if applicable
        if call.instance_id:
            self.costs_by_instance[call.instance_id] = (
                self.costs_by_instance.get(call.instance_id, 0.0) + call.total_cost
            )

        # Aggregate by model
        self.costs_by_model[call.model] = (
            self.costs_by_model.get(call.model, 0.0) + call.total_cost
        )

        # Store call details
        self.calls.append(call.to_dict())
        self.last_updated = datetime.now(timezone.utc).isoformat()

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "session_id": self.session_id,
            "total_cost": round(self.total_cost, 6),
            "total_prompt_tokens": self.total_prompt_tokens,
            "total_completion_tokens": self.total_completion_tokens,
            "total_tokens": self.total_tokens,
            "call_count": self.call_count,
            "costs_by_source": {
                k: round(v, 6) for k, v in self.costs_by_source.items()
            },
            "costs_by_instance": {
                k: round(v, 6) for k, v in self.costs_by_instance.items()
            },
            "costs_by_model": {k: round(v, 6) for k, v in self.costs_by_model.items()},
            "calls": self.calls,
            "created_at": self.created_at,
            "last_updated": self.last_updated,
        }


class CostTracker:
    """Tracks costs for a session."""

    def __init__(
        self, session_dir: Path, session_id: Optional[str] = None, enabled: bool = True
    ) -> None:
        self.session_dir: Path = session_dir
        self.session_id: str = session_id or session_dir.name
        self.enabled: bool = enabled
        self.cost_file: Path = session_dir / "session_costs.json"
        self.pricing: Dict[str, Dict[str, float]] = self._load_pricing()
        self._data: Optional[SessionCostData] = None

    def _load_pricing(self) -> Dict[str, Dict[str, float]]:
        """Load pricing from environment or use defaults."""
        pricing = DEFAULT_MODEL_PRICING.copy()

        # Check for custom pricing file
        custom_pricing_path = os.getenv("COST_PRICING_FILE")
        if custom_pricing_path and Path(custom_pricing_path).exists():
            try:
                with open(custom_pricing_path, "r") as f:
                    custom_pricing = json.load(f)
                    pricing.update(custom_pricing)
                    logger.info(f"Loaded custom pricing from {custom_pricing_path}")
            except Exception as e:
                logger.warning(f"Failed to load custom pricing: {e}")

        return pricing

    def get_model_pricing(self, model: str) -> Dict[str, float]:
        """Get pricing for a model, with fallback for unknown models."""
        # Try exact match first
        if model in self.pricing:
            return self.pricing[model]

        # Try pattern matching for wildcards (e.g., "ollama/*")
        for pattern, price in self.pricing.items():
            if pattern.endswith("/*"):
                prefix = pattern[:-2]
                if model.startswith(prefix):
                    return price

        # Return default for unknown models
        logger.debug(f"Unknown model pricing for {model}, using default")
        return DEFAULT_UNKNOWN_PRICING

    def calculate_cost(
        self,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        response_cost: Optional[float] = None,
    ) -> Tuple[float, float, float]:
        """
        Calculate cost from token usage.

        Args:
            model: Model name
            prompt_tokens: Number of input tokens
            completion_tokens: Number of output tokens
            response_cost: Optional cost from API response (e.g., x-litellm-response-cost)

        Returns:
            Tuple of (input_cost, output_cost, total_cost)
        """
        # If we have a response cost from the API, use it
        if response_cost is not None and response_cost > 0:
            # We don't have the breakdown, so split proportionally
            total = prompt_tokens + completion_tokens
            if total > 0:
                input_ratio = prompt_tokens / total
                input_cost = response_cost * input_ratio
                output_cost = response_cost * (1 - input_ratio)
            else:
                input_cost = response_cost / 2
                output_cost = response_cost / 2
            return input_cost, output_cost, response_cost

        # Calculate from pricing
        pricing = self.get_model_pricing(model)
        input_cost = (prompt_tokens / 1000.0) * pricing["input"]
        output_cost = (completion_tokens / 1000.0) * pricing["output"]
        total_cost = input_cost + output_cost

        return input_cost, output_cost, total_cost

    async def _ensure_data_loaded(self) -> None:
        """Ensure cost data is loaded from disk."""
        if self._data is not None:
            return

        if self.cost_file.exists():
            try:
                async with aiofiles.open(self.cost_file, "r") as f:
                    content = await f.read()
                    data = json.loads(content)
                    self._data = SessionCostData(
                        session_id=data.get("session_id", self.session_id),
                        total_cost=data.get("total_cost", 0.0),
                        total_prompt_tokens=data.get("total_prompt_tokens", 0),
                        total_completion_tokens=data.get("total_completion_tokens", 0),
                        total_tokens=data.get("total_tokens", 0),
                        call_count=data.get("call_count", 0),
                        costs_by_source=data.get("costs_by_source", {}),
                        costs_by_instance=data.get("costs_by_instance", {}),
                        costs_by_model=data.get("costs_by_model", {}),
                        calls=data.get("calls", []),
                        created_at=data.get("created_at", ""),
                        last_updated=data.get("last_updated", ""),
                    )
            except Exception as e:
                logger.warning(f"Failed to load cost data: {e}")
                self._data = SessionCostData(session_id=self.session_id)
        else:
            self._data = SessionCostData(session_id=self.session_id)

    async def _save_data(self) -> None:
        """Save cost data to disk."""
        if self._data is None:
            return

        try:
            async with aiofiles.open(self.cost_file, "w") as f:
                await f.write(json.dumps(self._data.to_dict(), indent=2))
        except Exception as e:
            logger.error(f"Failed to save cost data: {e}")

    async def record_call(
        self,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        source: str,
        instance_id: Optional[str] = None,
        latency_ms: float = 0.0,
        response_cost: Optional[float] = None,
    ) -> LLMCallCost:
        """
        Record a LLM call and its cost.

        Args:
            model: Model name
            prompt_tokens: Number of input tokens
            completion_tokens: Number of output tokens
            source: Source of the call (supervisor, summarization, triage, instance)
            instance_id: Optional instance ID if from a subagent
            latency_ms: Call latency in milliseconds
            response_cost: Optional cost from API response

        Returns:
            LLMCallCost object with calculated costs
        """
        if not self.enabled:
            return LLMCallCost(
                timestamp=datetime.now(timezone.utc).isoformat(),
                model=model,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=prompt_tokens + completion_tokens,
                input_cost=0.0,
                output_cost=0.0,
                total_cost=0.0,
                source=source,
                instance_id=instance_id,
                latency_ms=latency_ms,
            )

        input_cost, output_cost, total_cost = self.calculate_cost(
            model, prompt_tokens, completion_tokens, response_cost
        )

        call = LLMCallCost(
            timestamp=datetime.now(timezone.utc).isoformat(),
            model=model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            input_cost=input_cost,
            output_cost=output_cost,
            total_cost=total_cost,
            source=source,
            instance_id=instance_id,
            latency_ms=latency_ms,
        )

        await self._ensure_data_loaded()
        if self._data:
            self._data.add_call(call)
            await self._save_data()

        logger.debug(
            f"Recorded cost: ${total_cost:.6f} for {model} "
            f"({prompt_tokens}+{completion_tokens} tokens, source={source})"
        )

        return call

    async def get_session_costs(self) -> Dict[str, Any]:
        """Get aggregated session cost data."""
        await self._ensure_data_loaded()
        if self._data:
            return self._data.to_dict()
        return SessionCostData(session_id=self.session_id).to_dict()

    async def get_cost_summary(self) -> Dict[str, Any]:
        """Get a summary of session costs."""
        await self._ensure_data_loaded()
        if self._data is None:
            return {
                "total_cost": 0.0,
                "total_tokens": 0,
                "call_count": 0,
                "cost_by_source": {},
            }

        return {
            "total_cost": round(self._data.total_cost, 4),
            "total_tokens": self._data.total_tokens,
            "call_count": self._data.call_count,
            "cost_by_source": {
                k: round(v, 4) for k, v in self._data.costs_by_source.items()
            },
        }


def load_session_costs(session_dir: Path) -> Dict[str, Any]:
    """Load session costs from disk synchronously."""
    cost_file = session_dir / "session_costs.json"
    if not cost_file.exists():
        return {
            "session_id": session_dir.name,
            "total_cost": 0.0,
            "total_tokens": 0,
            "call_count": 0,
            "costs_by_source": {},
            "costs_by_instance": {},
            "costs_by_model": {},
        }

    try:
        with open(cost_file, "r") as f:
            return json.load(f)
    except Exception as e:
        logger.warning(f"Failed to load session costs: {e}")
        return {
            "session_id": session_dir.name,
            "total_cost": 0.0,
            "total_tokens": 0,
            "call_count": 0,
        }


def format_cost(cost: float) -> str:
    """Format cost as a human-readable string."""
    if cost < 0.01:
        return f"${cost:.4f}"
    elif cost < 1.0:
        return f"${cost:.3f}"
    else:
        return f"${cost:.2f}"


def format_tokens(tokens: int) -> str:
    """Format token count as a human-readable string."""
    if tokens < 1000:
        return str(tokens)
    elif tokens < 1_000_000:
        return f"{tokens / 1000:.1f}K"
    else:
        return f"{tokens / 1_000_000:.2f}M"

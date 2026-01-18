"""
Prompt registry and management for the supervisor API.

Provides a registry of all system prompts with the ability to:
- List all available prompts with metadata
- Get prompt content (custom override or default)
- Update prompts with custom content
- Reset prompts to defaults
"""

import json
import logging
import re
from pathlib import Path
from typing import Any, Optional

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class PromptInfo(BaseModel):
    """Information about a prompt."""

    id: str = Field(..., description="Unique identifier for the prompt")
    name: str = Field(..., description="Human-readable name")
    description: str = Field(..., description="Description of the prompt's purpose")
    category: str = Field(..., description="Category (supervisor, triage, specialist)")
    variables: list[str] = Field(
        default_factory=list, description="Variable placeholders in the prompt"
    )
    has_custom: bool = Field(
        default=False, description="Whether a custom override exists"
    )


class PromptContent(BaseModel):
    """Full prompt content."""

    id: str
    name: str
    description: str
    category: str
    variables: list[str]
    content: str = Field(..., description="The prompt content")
    is_custom: bool = Field(
        default=False, description="Whether this is a custom override"
    )
    default_content: Optional[str] = Field(
        default=None, description="The default content (if viewing custom)"
    )


class PromptUpdate(BaseModel):
    """Request to update a prompt."""

    content: str = Field(..., description="New prompt content")


# Registry of all available prompts with their metadata
PROMPT_REGISTRY: dict[str, dict[str, Any]] = {
    # Supervisor prompts
    "supervisor_main": {
        "name": "Supervisor System Prompt",
        "description": "Main system prompt for the supervisor orchestrator. Defines core responsibilities, tool usage guidelines, and strategic workflow.",
        "category": "supervisor",
        "module": "supervisor.prompts.supervisor_prompt",
        "function": "SupervisorPrompt.get_system_prompt",
        "static": False,
    },
    "supervisor_initial_context": {
        "name": "Initial Context Template",
        "description": "Template for formatting initial task context. Includes session config, duration, and task configuration.",
        "category": "supervisor",
        "module": "supervisor.prompts.supervisor_prompt",
        "function": "SupervisorPrompt.format_initial_context",
        "static": False,
    },
    "router": {
        "name": "Task Router Prompt",
        "description": "Routes tasks to specialist instances. Defines specialist capabilities and selection guidelines.",
        "category": "supervisor",
        "module": "supervisor.prompts.router_prompt",
        "function": "get_router_prompt",
        "static": True,
    },
    "summarization": {
        "name": "Context Summarization",
        "description": "Summarizes conversation context when approaching token limits. Preserves key decisions, findings, and state.",
        "category": "supervisor",
        "module": "supervisor.prompts.summarization_prompt",
        "function": "get_summarization_prompt",
        "static": True,
    },
    "continuation_context": {
        "name": "Session Continuation",
        "description": "Context for resuming sessions. Combines previous summary, task config, and vulnerability findings.",
        "category": "supervisor",
        "module": "supervisor.prompts.continuation_context_prompt",
        "function": "get_continuation_context_prompt",
        "static": True,
    },
    # Triage prompts
    "triage_system": {
        "name": "Triage System Prompt",
        "description": "System prompt for triage agent. Defines three-phase triage process and tool usage.",
        "category": "triage",
        "module": "supervisor.triage.prompts.system_prompt",
        "function": "get_triage_system_prompt",
        "static": True,
    },
    "triage_initial_review": {
        "name": "Initial Review (Phase 1)",
        "description": "First-pass vulnerability review. Verifies scope, completeness, and legitimacy.",
        "category": "triage",
        "module": "supervisor.triage.prompts.initial_review_prompt",
        "function": "get_initial_review_prompt",
        "static": True,
    },
    "triage_validation": {
        "name": "Validation (Phase 2)",
        "description": "Reproduction and validation phase. Attempts to reproduce reported vulnerabilities.",
        "category": "triage",
        "module": "supervisor.triage.prompts.validation_prompt",
        "function": "get_validation_prompt",
        "static": True,
    },
    "triage_severity": {
        "name": "Severity Assessment (Phase 3)",
        "description": "CVSS-based severity classification. Assigns severity ratings with justification.",
        "category": "triage",
        "module": "supervisor.triage.prompts.severity_prompt",
        "function": "get_severity_prompt",
        "static": True,
    },
}


def extract_variables(content: str) -> list[str]:
    """Extract variable placeholders from prompt content."""
    # Match {variable_name} patterns
    pattern = r"\{(\w+)\}"
    matches = re.findall(pattern, content)
    # Return unique variables, preserving order
    seen = set()
    result = []
    for var in matches:
        if var not in seen:
            seen.add(var)
            result.append(var)
    return result


class PromptStore:
    """
    Manages prompt storage and retrieval.

    Custom prompts are stored in configs/prompts/ directory.
    Default prompts are loaded from the Python modules.
    """

    # Maximum size for prompt content (1MB)
    MAX_PROMPT_SIZE = 1_000_000

    def __init__(self, prompts_dir: Optional[Path] = None):
        """
        Initialize the prompt store.

        Args:
            prompts_dir: Directory for custom prompt storage.
                        Defaults to ./configs/prompts
        """
        self.prompts_dir = prompts_dir or Path("./configs/prompts")
        self.prompts_dir.mkdir(parents=True, exist_ok=True)
        self._default_cache: dict[str, str] = {}

    def _validate_prompt_id(self, prompt_id: str) -> None:
        """
        Validate that a prompt ID is safe and doesn't contain path traversal.

        Args:
            prompt_id: The prompt identifier to validate

        Raises:
            ValueError: If the prompt ID is invalid or contains path traversal
        """
        if "/" in prompt_id or "\\" in prompt_id or ".." in prompt_id:
            raise ValueError(f"Invalid prompt ID: {prompt_id}")

    def _get_prompt_file(self, prompt_id: str) -> Path:
        """Get the file path for a custom prompt."""
        self._validate_prompt_id(prompt_id)
        return self.prompts_dir / f"{prompt_id}.txt"

    def _get_meta_file(self, prompt_id: str) -> Path:
        """Get the metadata file path for a custom prompt."""
        self._validate_prompt_id(prompt_id)
        return self.prompts_dir / f"{prompt_id}.meta.json"

    def _load_default_content(self, prompt_id: str) -> str:
        """Load the default prompt content from Python module."""
        if prompt_id in self._default_cache:
            return self._default_cache[prompt_id]

        if prompt_id not in PROMPT_REGISTRY:
            raise ValueError(f"Unknown prompt: {prompt_id}")

        info = PROMPT_REGISTRY[prompt_id]

        # For now, we'll read the source file directly to get the raw template
        # This is more maintainable than executing the functions with dummy args
        try:
            content = self._read_prompt_from_source(prompt_id, info)
            self._default_cache[prompt_id] = content
            return content
        except (OSError, FileNotFoundError, ValueError, AttributeError) as e:
            logger.error(f"Failed to load default prompt {prompt_id}: {e}")
            return f"# Error loading prompt: {e}"

    def _read_prompt_from_source(self, prompt_id: str, info: dict[str, Any]) -> str:
        """Read prompt content from source file."""
        module_path = info["module"].replace(".", "/") + ".py"
        source_file = Path(module_path)

        if not source_file.exists():
            raise FileNotFoundError(f"Source file not found: {source_file}")

        content = source_file.read_text()

        # For static functions, extract the string content
        if info.get("static", False):
            # Look for the return statement with the prompt string
            func_name = info["function"].split(".")[-1]

            # Find the function and extract its content
            # This is a simple extraction - handles most common cases
            lines = content.split("\n")
            in_function = False
            in_string = False
            string_content = []
            quote_type = None

            for line in lines:
                if f"def {func_name}" in line:
                    in_function = True
                    continue

                if in_function:
                    # Check for return statement with string
                    if "return " in line and ('"""' in line or "'''" in line):
                        # Multi-line string starts
                        quote_type = '"""' if '"""' in line else "'''"
                        start_idx = line.find(quote_type)
                        rest = line[start_idx + 3 :]
                        if quote_type in rest:
                            # Single line with quotes on both ends
                            end_idx = rest.find(quote_type)
                            return rest[:end_idx]
                        string_content.append(rest)
                        in_string = True
                    elif in_string:
                        if quote_type and quote_type in line:
                            # End of multi-line string
                            end_idx = line.find(quote_type)
                            string_content.append(line[:end_idx])
                            return "\n".join(string_content)
                        else:
                            string_content.append(line)
                    elif 'return f"""' in line or "return f'''" in line:
                        # f-string - extract similarly
                        quote_type = '"""' if '"""' in line else "'''"
                        start_idx = line.find(quote_type)
                        rest = line[start_idx + 3 :]
                        string_content.append(rest)
                        in_string = True

            if string_content:
                return "\n".join(string_content)

        # For class methods like SupervisorPrompt.get_system_prompt
        # Read the entire source and extract the relevant method
        if "." in info["function"]:
            class_name, method_name = info["function"].split(".")
            lines = content.split("\n")
            in_class = False
            in_method = False
            in_string = False
            string_content = []
            quote_type = None

            for line in lines:
                if f"class {class_name}" in line:
                    in_class = True
                    continue

                if in_class and f"def {method_name}" in line:
                    in_method = True
                    continue

                if in_method:
                    if "return " in line and ('"""' in line or "'''" in line):
                        quote_type = '"""' if '"""' in line else "'''"
                        start_idx = line.find(quote_type)
                        rest = line[start_idx + 3 :]
                        if quote_type in rest:
                            end_idx = rest.find(quote_type)
                            return rest[:end_idx]
                        string_content.append(rest)
                        in_string = True
                    elif 'return f"""' in line or "return f'''" in line:
                        quote_type = '"""' if '"""' in line else "'''"
                        start_idx = line.find(quote_type)
                        rest = line[start_idx + 3 :]
                        string_content.append(rest)
                        in_string = True
                    elif in_string:
                        if quote_type and quote_type in line:
                            end_idx = line.find(quote_type)
                            string_content.append(line[:end_idx])
                            return "\n".join(string_content)
                        else:
                            string_content.append(line)

            if string_content:
                return "\n".join(string_content)

        # Fallback - just return the whole file content
        return content

    def has_custom(self, prompt_id: str) -> bool:
        """Check if a custom override exists for a prompt."""
        return self._get_prompt_file(prompt_id).exists()

    def list_prompts(self) -> list[PromptInfo]:
        """List all available prompts with metadata."""
        result = []
        for prompt_id, info in PROMPT_REGISTRY.items():
            # Load content to extract variables
            try:
                content = self.get_content(prompt_id)
                variables = extract_variables(content)
            except (ValueError, OSError):
                variables = []

            result.append(
                PromptInfo(
                    id=prompt_id,
                    name=info["name"],
                    description=info["description"],
                    category=info["category"],
                    variables=variables,
                    has_custom=self.has_custom(prompt_id),
                )
            )

        # Sort by category, then name
        return sorted(result, key=lambda p: (p.category, p.name))

    def get_content(self, prompt_id: str, include_default: bool = False) -> str:
        """
        Get prompt content (custom if exists, otherwise default).

        Args:
            prompt_id: The prompt identifier
            include_default: If True and custom exists, also return default

        Returns:
            The prompt content string
        """
        if prompt_id not in PROMPT_REGISTRY:
            raise ValueError(f"Unknown prompt: {prompt_id}")

        custom_file = self._get_prompt_file(prompt_id)
        if custom_file.exists():
            return custom_file.read_text()

        return self._load_default_content(prompt_id)

    def get_prompt(self, prompt_id: str) -> PromptContent:
        """Get full prompt details including content."""
        if prompt_id not in PROMPT_REGISTRY:
            raise ValueError(f"Unknown prompt: {prompt_id}")

        info = PROMPT_REGISTRY[prompt_id]
        custom_file = self._get_prompt_file(prompt_id)
        is_custom = custom_file.exists()

        if is_custom:
            content = custom_file.read_text()
            default_content = self._load_default_content(prompt_id)
        else:
            content = self._load_default_content(prompt_id)
            default_content = None

        return PromptContent(
            id=prompt_id,
            name=info["name"],
            description=info["description"],
            category=info["category"],
            variables=extract_variables(content),
            content=content,
            is_custom=is_custom,
            default_content=default_content,
        )

    def update_prompt(self, prompt_id: str, content: str) -> PromptContent:
        """
        Save a custom prompt override.

        Args:
            prompt_id: The prompt identifier
            content: The new prompt content

        Returns:
            Updated prompt details

        Raises:
            ValueError: If prompt_id is unknown or content exceeds size limit
        """
        if prompt_id not in PROMPT_REGISTRY:
            raise ValueError(f"Unknown prompt: {prompt_id}")

        # Validate content size to prevent disk/memory exhaustion
        if len(content) > self.MAX_PROMPT_SIZE:
            raise ValueError(
                f"Prompt content exceeds maximum size of {self.MAX_PROMPT_SIZE} bytes"
            )

        # Save custom content
        prompt_file = self._get_prompt_file(prompt_id)
        prompt_file.write_text(content)

        # Save metadata
        meta_file = self._get_meta_file(prompt_id)
        meta = {
            "prompt_id": prompt_id,
            "custom": True,
        }
        meta_file.write_text(json.dumps(meta, indent=2))

        logger.info(f"Saved custom prompt: {prompt_id}")

        return self.get_prompt(prompt_id)

    def reset_prompt(self, prompt_id: str) -> PromptContent:
        """
        Reset a prompt to its default content.

        Args:
            prompt_id: The prompt identifier

        Returns:
            The prompt with default content
        """
        if prompt_id not in PROMPT_REGISTRY:
            raise ValueError(f"Unknown prompt: {prompt_id}")

        # Remove custom files if they exist
        prompt_file = self._get_prompt_file(prompt_id)
        meta_file = self._get_meta_file(prompt_id)

        if prompt_file.exists():
            prompt_file.unlink()
        if meta_file.exists():
            meta_file.unlink()

        logger.info(f"Reset prompt to default: {prompt_id}")

        return self.get_prompt(prompt_id)


# Global prompt store instance
prompt_store = PromptStore()

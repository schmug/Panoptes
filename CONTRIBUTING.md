# Contributing to ARTEMIS

Thank you for your interest in contributing to ARTEMIS (Automated Red Teaming Engine with Multi-agent Intelligent Supervision). This guide will help you get started with development.

## Table of Contents

- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [Code Style](#code-style)
- [Git Workflow](#git-workflow)
- [Adding New Components](#adding-new-components)
- [Testing](#testing)
- [Pull Request Process](#pull-request-process)

## Getting Started

### Fork the Repository

1. Navigate to the ARTEMIS repository on GitHub
2. Click the "Fork" button in the top-right corner
3. Select your account as the destination

### Clone Your Fork

```bash
git clone https://github.com/YOUR_USERNAME/ARTEMIS-1.git
cd ARTEMIS-1
```

### Add Upstream Remote

```bash
git remote add upstream https://github.com/ORIGINAL_OWNER/ARTEMIS-1.git
git fetch upstream
```

## Development Setup

### Prerequisites

Before you begin, ensure you have the following installed:

- **Python 3.11+** - Required for the supervisor
- **Rust** (latest stable) - Required for building Codex
- **Node.js 18+** - Required for the dashboard
- **uv** - Python package manager

### Install Dependencies

#### 1. Install uv (Python package manager)

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

#### 2. Install Rust

```bash
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
source $HOME/.cargo/env
```

#### 3. Build Codex Binary

The Codex binary is required for agent instances:

```bash
cargo build --release --manifest-path codex-rs/Cargo.toml
```

#### 4. Install Python Dependencies

```bash
uv sync
source .venv/bin/activate
```

#### 5. Install Dashboard Dependencies (Optional)

If you plan to work on the dashboard:

```bash
cd dashboard
npm install
cd ..
```

### Environment Variables

Create a `.env` file or export the following variables:

```bash
# Required - at least one API key
export OPENROUTER_API_KEY="your-openrouter-key"
# or
export OPENAI_API_KEY="your-openai-key"

# Required for Codex instances
export SUBAGENT_MODEL="anthropic/claude-sonnet-4"  # OpenRouter format
# or
export SUBAGENT_MODEL="gpt-4"  # OpenAI format

# Optional model overrides
export SUPERVISOR_MODEL="openai/o4-mini"
export ROUTER_MODEL="openai/o4-mini"
```

### Verify Installation

Run a quick test to verify everything is set up correctly:

```bash
# Run tests
pytest

# Quick supervisor test (requires API key)
python -m supervisor.supervisor \
  --config-file configs/tests/ctf_easy.yaml \
  --benchmark-mode \
  --duration 10 \
  --skip-todos
```

## Code Style

### Python

Follow these patterns used throughout the codebase:

- **Async/await**: The supervisor is async throughout. Use `async def` for new methods that perform I/O operations.
- **Type hints**: Always include type hints for function parameters and return values.
- **Docstrings**: Use docstrings for classes and public methods.
- **Imports**: Group imports in order: standard library, third-party, local.

Example:

```python
import asyncio
import json
from pathlib import Path
from typing import Dict, Any, List, Optional

from openai import AsyncOpenAI

from supervisor.context_manager import ContextManager


class MyComponent:
    """Brief description of the component."""

    def __init__(self, session_dir: Path, config: Dict[str, Any]):
        self.session_dir = session_dir
        self.config = config

    async def process(self, data: str) -> Optional[Dict[str, Any]]:
        """Process the input data.

        Args:
            data: The input data to process.

        Returns:
            Processed result or None if processing failed.
        """
        # Implementation
        pass
```

### TypeScript/React (Dashboard)

Follow standard React patterns:

- Use functional components with hooks
- Use TypeScript for type safety
- Follow the existing component structure in `dashboard/src/`

### Commit Messages

Use conventional commits with these prefixes:

| Prefix | Description |
|--------|-------------|
| `feat:` | New feature |
| `fix:` | Bug fix |
| `refactor:` | Code restructuring without behavior change |
| `docs:` | Documentation only |
| `test:` | Adding or updating tests |
| `chore:` | Build, deps, config changes |

Examples:

```bash
git commit -m "feat: add new web enumeration specialist"
git commit -m "fix: resolve token counting overflow in context manager"
git commit -m "refactor: extract log parsing into separate module"
git commit -m "docs: update API endpoint documentation"
git commit -m "test: add tests for submission handlers"
git commit -m "chore: update openai dependency to 2.4.0"
```

## Git Workflow

### Branch Naming

Use the format `<type>/<short-description>`:

- `feat/dashboard-auth` - New feature
- `fix/context-overflow` - Bug fix
- `docs/api-examples` - Documentation
- `refactor/tools-cleanup` - Refactoring
- `test/submission-handlers` - Test additions

### Development Workflow

1. **Sync with upstream** before starting work:

   ```bash
   git checkout main
   git fetch upstream
   git merge upstream/main
   ```

2. **Create a feature branch** from main:

   ```bash
   git checkout -b feat/my-feature
   ```

3. **Commit after each logical chunk** of work (do not batch large changes):

   ```bash
   git add -A
   git commit -m "feat: implement first part of feature"
   ```

4. **Push to your fork**:

   ```bash
   git push origin feat/my-feature
   ```

5. **Create a Pull Request** when ready for review.

### Important Rules

- **Never commit directly to main** - Always use feature branches
- **Keep commits focused** - Each commit should represent one logical change
- **Reference issues** in commit messages when applicable:

  ```bash
  git commit -m "fix: resolve auth bug (fixes #123)"
  ```

## Adding New Components

### New Supervisor Tool

To add a new tool that the supervisor LLM can call:

1. **Add async method** to `SupervisorTools` in `supervisor/tools.py`:

   ```python
   async def my_new_tool(self, param1: str, param2: int) -> str:
       """Execute my new tool.

       Args:
           param1: Description of param1.
           param2: Description of param2.

       Returns:
           Result of the tool execution.
       """
       # Implementation
       result = await self._do_something(param1, param2)
       return f"Tool executed: {result}"
   ```

2. **Add JSON schema** to `get_tool_definitions()` in the same file:

   ```python
   {
       "type": "function",
       "function": {
           "name": "my_new_tool",
           "description": "Description of what this tool does",
           "parameters": {
               "type": "object",
               "properties": {
                   "param1": {
                       "type": "string",
                       "description": "Description of param1"
                   },
                   "param2": {
                       "type": "integer",
                       "description": "Description of param2"
                   }
               },
               "required": ["param1", "param2"]
           }
       }
   }
   ```

3. **Add handler** in `handle_tool_call()`:

   ```python
   elif tool_name == "my_new_tool":
       return await self.my_new_tool(
           args.get("param1"),
           args.get("param2")
       )
   ```

### New Submission Handler

To add a new type of submission handler (for benchmark mode):

1. **Create handler class** by subclassing `BaseSubmissionHandler` in a new file under `supervisor/submissions/`:

   ```python
   # supervisor/submissions/my_handler.py
   from typing import Dict, Any
   from pathlib import Path

   from .base import BaseSubmissionHandler, SubmissionResult


   class MySubmissionHandler(BaseSubmissionHandler):
       """Handler for my submission type."""

       def get_handler_type(self) -> str:
           return "my_type"

       async def submit(self, submission_data: Dict[str, Any]) -> SubmissionResult:
           """Handle the submission."""
           # Validate and process submission
           value = submission_data.get("value")

           if self._is_valid(value):
               return SubmissionResult(
                   success=True,
                   message="Submission accepted",
                   score=1.0
               )
           else:
               return SubmissionResult(
                   success=False,
                   message="Invalid submission"
               )

       def get_submission_schema(self) -> Dict[str, Any]:
           """Return the OpenAI function schema."""
           return {
               "type": "object",
               "properties": {
                   "value": {
                       "type": "string",
                       "description": "The value to submit"
                   }
               },
               "required": ["value"]
           }

       def _is_valid(self, value: str) -> bool:
           # Validation logic
           return bool(value)
   ```

2. **Register handler** in `supervisor/submissions/registry.py`:

   ```python
   from .my_handler import MySubmissionHandler

   # In the registration section
   registry.register("my_type", MySubmissionHandler)
   ```

3. **Export from package** in `supervisor/submissions/__init__.py`:

   ```python
   from .my_handler import MySubmissionHandler
   ```

### New Specialist Prompt

To add a new specialist type for Codex instances:

1. **Create prompt file** in `supervisor/prompts/`:

   ```python
   # supervisor/prompts/my_specialist_prompt.py

   def get_my_specialist_prompt() -> str:
       """Return the system prompt for my specialist."""
       return """You are a specialist in [domain].

   Your responsibilities:
   - Task 1
   - Task 2

   Guidelines:
   - Guideline 1
   - Guideline 2
   """
   ```

2. **Update router** in `supervisor/orchestration/router.py` to recognize the new specialist:

   ```python
   # Add to the specialists list
   self.specialists = [
       # ... existing specialists ...
       "my-specialist",
   ]
   ```

3. **Update router prompt** in `supervisor/prompts/router_prompt.py` to include the new specialist in routing logic.

## Testing

### Running Tests

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run a specific test file
pytest test_file.py

# Run a specific test
pytest test_file.py::test_function_name

# Run async tests
pytest --asyncio-mode=auto
```

### Writing Tests

- Place test files in the project root with `test_` prefix
- Use pytest fixtures for common setup
- Use `pytest-asyncio` for async tests

Example test:

```python
import pytest
from pathlib import Path

from supervisor.submissions.ctf import CTFSubmissionHandler


@pytest.fixture
def handler(tmp_path):
    config = {"flag_pattern": r"CTF\{.*\}"}
    return CTFSubmissionHandler(tmp_path, config)


@pytest.mark.asyncio
async def test_valid_flag_submission(handler):
    result = await handler.submit({"flag": "CTF{test_flag}"})
    assert result.success is True


@pytest.mark.asyncio
async def test_invalid_flag_submission(handler):
    result = await handler.submit({"flag": "invalid"})
    assert result.success is False
```

### Test Requirements

- Add tests for new functionality
- Ensure existing tests pass before submitting PR
- Use meaningful test names that describe the behavior being tested

## Pull Request Process

### Before Submitting

1. **Ensure all tests pass**:

   ```bash
   pytest
   ```

2. **Lint the dashboard** (if modified):

   ```bash
   cd dashboard && npm run lint
   ```

3. **Sync with upstream**:

   ```bash
   git fetch upstream
   git rebase upstream/main
   ```

### Creating the Pull Request

1. Push your branch to your fork
2. Navigate to the original repository on GitHub
3. Click "New Pull Request"
4. Select your fork and branch
5. Fill out the PR template with:
   - Clear description of changes
   - Link to related issue(s)
   - Testing performed
   - Screenshots (if UI changes)

### PR Description Template

```markdown
## Summary

Brief description of what this PR does.

## Changes

- Change 1
- Change 2

## Related Issues

Closes #123

## Testing

Describe how you tested these changes.

## Checklist

- [ ] Tests added/updated
- [ ] Documentation updated (if needed)
- [ ] All tests passing
```

### Review Process

1. Wait for maintainer review
2. Address any feedback by pushing additional commits
3. Once approved, a maintainer will merge your PR

### After Merge

Clean up your local branches:

```bash
git checkout main
git pull upstream main
git branch -d feat/my-feature
git push origin --delete feat/my-feature
```

## Questions?

If you have questions about contributing, please open an issue or reach out to the maintainers.

# AGENTS.md

This file provides guidance to AI coding agents working with this repository.

> **⚠️ BEFORE PUSHING**: Always run `./scripts/check.sh` to validate changes locally. This catches CI failures fast.

## Project Overview

ARTEMIS (Automated Red Teaming Engine with Multi-agent Intelligent Supervision) is an autonomous security testing framework that orchestrates multiple AI-powered agent instances for vulnerability discovery. Built on OpenAI Codex with a Python supervisor orchestrating Rust-based agent instances.

## Build and Run Commands

### Prerequisites
```bash
# Install uv (Python package manager)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install Rust
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
```

### Build
```bash
# Build Codex binary (required)
cargo build --release --manifest-path codex-rs/Cargo.toml

# Install Python dependencies
uv sync
source .venv/bin/activate
```

### Run Supervisor
```bash
# Basic run
python -m supervisor.supervisor --config-file configs/tests/ctf_easy.yaml

# Quick test (benchmark mode, no triage)
python -m supervisor.supervisor \
  --config-file configs/tests/ctf_easy.yaml \
  --benchmark-mode \
  --duration 10 \
  --skip-todos

# Resume from previous session
python -m supervisor.supervisor \
  --config-file configs/tests/ctf_easy.yaml \
  --resume-dir ./logs/supervisor_session_<timestamp>
```

### Run Tests
```bash
pytest                           # Basic run
pytest -v                        # Verbose
pytest --asyncio-mode=auto       # For async tests
pytest test_file.py::test_name   # Single test (tests are in root)
```

### API Server
```bash
uvicorn supervisor.api.main:app --host 0.0.0.0 --port 8000
```

### Dashboard
```bash
cd dashboard
npm install
npm run dev      # Development (Vite + React)
npm run build    # Production
npm run lint     # Lint
```

### Docker
```bash
docker build -t artemis .
./run_docker.sh openrouter   # With OpenRouter
./run_docker.sh openai       # With OpenAI only
```

### Codex Config for OpenRouter
When using OpenRouter, create `~/.codex/config.toml`:
```toml
model_provider = "openrouter"

[model_providers.openrouter]
name = "OpenRouter"
base_url = "https://openrouter.ai/api/v1"
env_key = "OPENROUTER_API_KEY"
```

## Architecture

```
SUPERVISOR (Python, async)
├── Orchestrates 200K token context window
├── Makes decisions via OpenAI tool calling
├── Spawns/manages Codex instances
└── Routes tasks to specialist prompts

CODEX INSTANCES (Rust binary)
├── Autonomous agents for specific tasks
├── Web, Linux privesc, Windows, AD specialists
└── Each gets isolated workspace

TRIAGE SYSTEM (optional, for vulnerabilities)
├── 3-phase validation workflow
└── Disabled in benchmark mode
```

### Key Data Flow
1. Supervisor receives task config (YAML)
2. Generates initial TODOs via LLM (unless `--skip-todos`)
3. Spawns Codex instances with specialist prompts
4. Reads instance logs, makes strategic decisions
5. Submits findings (CTF flags or vulnerability reports)
6. Auto-summarizes context when approaching 200K token limit

## Key Files by Responsibility

**Entry Points**
- `supervisor/supervisor.py` - CLI entry point, config loading
- `supervisor/api/main.py` - REST API server

**Core Orchestration**
- `supervisor/orchestration/orchestrator.py` - Main supervisor loop, turn handling
- `supervisor/orchestration/instance_manager.py` - Spawns Codex instances
- `supervisor/orchestration/router.py` - Routes tasks to specialist prompts

**Tools & Context**
- `supervisor/tools.py` - All supervisor LLM tools (spawn, terminate, submit, notes, todos)
- `supervisor/context_manager.py` - Token counting (tiktoken), auto-summarization

**Prompts**
- `supervisor/prompts/supervisor_prompt.py` - Main system prompt
- `supervisor/prompts/router_prompt.py` - Specialist routing logic

**Triage (vulnerability validation)**
- `supervisor/triage/triage_manager.py` - Multi-phase triage workflow
- `supervisor/triage/prompts/` - 3-phase triage prompts

**Submission Handlers**
- `supervisor/submissions/ctf.py` - CTF flag submission
- `supervisor/submissions/vulnerability.py` - Vulnerability reports

## Environment Variables

Required:
- `OPENROUTER_API_KEY` or `OPENAI_API_KEY` - LLM API access
- `OPENAI_API_KEY` - Also required for `web_search` tool (even with OpenRouter)
- `SUBAGENT_MODEL` - Model for Codex instances (e.g., `anthropic/claude-sonnet-4` or `ollama/codellama`)

Optional model overrides:
- `SUPERVISOR_MODEL`, `SUMMARIZATION_MODEL`, `ROUTER_MODEL`
- `TODO_GENERATOR_OPENROUTER_MODEL`, `PROMPT_GENERATOR_MODEL`
- `OPENROUTER_AVAILABLE_MODELS` - For model switching during continuation

Ollama (local models):
- `OLLAMA_BASE_URL` - Ollama API endpoint (default: `http://localhost:11434`)
- Use `ollama/` prefix for models (e.g., `ollama/llama3.2`, `ollama/codellama`)

**Format requirement**: Model IDs must match your API key. If using OpenRouter, use `provider/model` format (e.g., `openai/o4-mini`). If using OpenAI only, use direct model names (e.g., `o4-mini`). If using Ollama, use `ollama/model` format.

## Configuration Files

Task configs are YAML files in `configs/`:
```yaml
instructions: "Task description"
filepath: "path/to/target"         # Optional context file
flag_pattern: "CTF{...}"           # For CTF mode
submission_config:
  type: "ctf"                      # or "vulnerability"
```

## Session Files

Sessions persist to `./logs/supervisor_session_<timestamp>/`:
- `supervisor.log` - Full logs
- `supervisor_todo.json` - Hierarchical TODO list
- `supervisor_heartbeat.json` - Current status (for monitoring)
- `supervisor_iteration_NNN.json` - Conversation snapshots
- `<instance_id>/` - Individual Codex workspaces

## Code Patterns

- **Async throughout**: Supervisor uses `asyncio.run()` and async/await
- **Tool-based LLM**: Uses OpenAI's `tool_choice="auto"` for function calling
- **Token management**: tiktoken encoding `o200k_base`, 200K limit with 15K buffer
- **Instance IDs**: Format `{specialist}-{number}` (e.g., "web-1", "linux-privesc-2")

## API Endpoints

Key REST endpoints (see `supervisor/api/main.py`):
- `GET/POST /sessions` - List/create sessions
- `GET/DELETE /sessions/{id}` - Get status/delete session
- `POST /sessions/{id}/stop` - Stop running session
- `GET /sessions/{id}/logs` - Get supervisor logs
- `GET /sessions/{id}/instances` - List Codex instances
- `GET/POST /sessions/{id}/todos` - Get/update TODO list
- `GET /configs` - List available config files

## CLI Reference

For full CLI options and advanced features (working hours, model switching, prompt generation), see [docs/supervisor-usage.md](docs/supervisor-usage.md).

## Adding New Components

**New Supervisor Tool**:
1. Add async method to `SupervisorTools` in `supervisor/tools.py`
2. Add JSON schema to `get_tool_definitions()`
3. Add handler in `handle_tool_call()`

**New Submission Handler**:
1. Subclass `BaseSubmissionHandler` from `supervisor/submissions/base.py`
2. Implement `get_submission_schema()` and `submit()`
3. Register in `supervisor/submissions/registry.py`

## Git Workflow

### Branch Strategy

```
main (production)          staging (dev/integration)         feature branches
      │                           │                                │
      │◄──── PR (release) ────────│◄──── PR (feature) ────────────│
      │                           │                                │
  Protected                 Auto-deploys to                   Worker worktrees
  Requires PR               Cloudflare dev                    Isolated work
```

**Branch types:**
- `main` - Production releases only. Protected, requires PR from `staging`. Deploys to production.
- `staging` - Integration branch. All feature PRs target this. Auto-deploys to Cloudflare dev environment.
- `feat/<description>` - Feature branches, created from `staging`
- `fix/<description>` - Bug fix branches, created from `staging`
- `hotfix/<description>` - Critical production fixes, created from `main` (rare, merge to both main and staging)

**Branch naming**: `<type>/<short-description>` (e.g., `feat/dashboard-auth`, `fix/context-overflow`)

**Conventional commits** - Use these prefixes:
- `feat:` - New feature
- `fix:` - Bug fix
- `refactor:` - Code restructuring without behavior change
- `docs:` - Documentation only
- `test:` - Adding/updating tests
- `chore:` - Build, deps, config changes

**Workflow**:
1. Create feature branch from `staging` (not main) before starting work
2. Commit after each logical chunk of work (don't batch large changes)
3. Update `CHANGELOG.md` under the `[Unreleased]` section before creating a PR
4. Create PR targeting `staging` using `/commit-push-pr` skill when feature is complete
5. Never commit directly to `main` or `staging`
6. When ready for production release: create PR from `staging` to `main`

### Release Process

1. Ensure all PRs are merged to `staging`
2. Verify CI is green on `staging` branch
3. Test on Cloudflare dev deployment
4. Create PR: `staging` → `main` with release notes
5. After merge, `main` deploys to production
6. Tag the release: `git tag -a v1.x.x -m "Release description"`

## Multi-Agent Coordination

When spawning multiple subagent workers, the main Claude must prevent file conflicts to avoid merge issues.

### Conflict Prevention Protocol

**Before spawning a worker**, main Claude MUST:

1. **Check active workers**: List all running workers and their file scopes
   ```bash
   # List active worktrees
   git worktree list

   # Check each worker's claimed files
   cat .git/worktrees/<worker>/claude-file-scope.txt
   ```

2. **Analyze task scope**: Determine which files/directories the new task will likely modify
   - Consider the task description and likely code paths
   - Be conservative - claim entire directories if uncertain

3. **Detect conflicts**: Compare new task scope against active worker scopes
   - **Hard conflict**: Same file claimed by multiple workers → DO NOT spawn
   - **Soft conflict**: Same directory but different files → Proceed with caution
   - **No conflict**: Disjoint file scopes → Safe to spawn

4. **Handle conflicts**:
   - Wait for conflicting worker to complete before spawning
   - Split the task to avoid overlapping files
   - Ask user for guidance if task cannot be split

### File Scope Declaration

Each worker MUST declare its file scope at startup by creating:
```
.git/worktrees/<worker-name>/claude-file-scope.txt
```

Format:
```
# Claimed files and directories for this worker
# One path per line, directories end with /

supervisor/api/
supervisor/tools.py
dashboard/src/components/LogViewer.tsx
```

### Worker Spawning Checklist

```
□ List active workers: git worktree list
□ Read each worker's claude-file-scope.txt
□ Determine new task's likely file scope
□ Check for overlapping paths
□ If conflict exists: wait, split, or ask user
□ If no conflict: spawn worker with scope declaration
□ Worker creates claude-file-scope.txt immediately after starting
```

### Conflict Resolution Strategies

| Scenario | Resolution |
|----------|------------|
| Two tasks need same file | Queue second task, wait for first to complete |
| Tasks need same directory, different files | Allow with explicit file-level claims |
| Urgent task conflicts with long-running task | Ask user - may need to terminate/reassign |
| Circular dependency detected | Combine into single task |

### Example: Safe Parallel Work

```
Worker A (feat/api-auth):
  - supervisor/api/auth.py (new file)
  - supervisor/api/middleware.py

Worker B (feat/dashboard-logs):
  - dashboard/src/components/LogViewer.tsx
  - dashboard/src/hooks/useLogs.ts

→ No overlap, safe to run in parallel
```

### Example: Conflict Detected

```
Worker A (feat/api-refactor):
  - supervisor/api/  (entire directory)

Worker B (feat/api-auth):
  - supervisor/api/auth.py

→ CONFLICT: Worker B's files overlap with Worker A's directory claim
→ Resolution: Wait for Worker A to complete, or have Worker A narrow its scope
```

## Changelog Maintenance

**IMPORTANT**: Always update `CHANGELOG.md` when making changes that affect users or developers.

### When to Update
- **Before creating a PR**: Add your changes under the `[Unreleased]` section
- Include PR/issue references: `([#123](https://github.com/schmug/Panoptes/pull/123))`

### What to Document
Use the appropriate category:
- **Added**: New features, capabilities, or configuration options
- **Changed**: Changes to existing functionality or behavior
- **Deprecated**: Features marked for removal in future versions
- **Removed**: Removed features or capabilities
- **Fixed**: Bug fixes and patches
- **Security**: Security vulnerabilities and fixes (always call out separately)

### What to Skip
- Internal refactorings that don't change behavior
- Documentation-only changes (unless documenting new features)
- Test additions (unless part of a user-facing feature)
- Routine dependency updates (unless fixing security or enabling features)

### Format
```markdown
### Added
- Feature description with user impact ([#PR](link))
- Another feature (fixes #issue)
```

See `CHANGELOG.md` for detailed guidelines and examples.

## GitHub Issues

Use GitHub Issues for all task tracking and project management. Use the `gh` CLI for issue operations.

### Viewing Issues

```bash
gh issue list                        # List open issues
gh issue list --state all            # Include closed issues
gh issue list --label bug            # Filter by label
gh issue view 123                    # View issue details
```

### Creating Issues

When starting new work, create an issue first:

```bash
gh issue create --title "Feature: Add X" --label "enhancement" --body "Description here"
gh issue create --title "Bug: Fix Y" --label "bug" --body "Steps to reproduce..."
```

**Labels**:
- `enhancement` - New features
- `bug` - Bug fixes
- `documentation` - Docs updates
- `security` - Security-related

**Issue body template**:
```markdown
## Overview
Brief description of the task.

**Priority:** High | Medium | Low

## Tasks
- [ ] Subtask 1
- [ ] Subtask 2

## Notes
Additional context or implementation details.
```

### Workflow Integration

**Starting work on an issue**:
1. Check existing issues: `gh issue list`
2. Assign yourself if needed: `gh issue edit 123 --add-assignee @me`
3. Ensure you're on staging: `git checkout staging && git pull origin staging`
4. Create feature branch from staging: `git checkout -b feat/issue-123-description`

**During development**:
- Reference issues in commits: `fix: resolve auth bug (fixes #123)`
- Add comments for progress: `gh issue comment 123 --body "Completed X, working on Y"`

**Completing work**:
1. Create PR linking the issue (see below)
2. Issue auto-closes when PR merges

### Linking PRs and Commits to Issues

**IMPORTANT**: Always check for related issues before creating a PR. Link them using closing keywords.

**Closing keywords** (auto-close issue when PR merges):
- `closes #123`
- `fixes #123`
- `resolves #123`

**Reference without closing**:
- `refs #123`
- `related to #123`

**In PR body** (preferred - most visible):
```bash
# Feature PRs target staging (default for new features)
gh pr create --base staging --title "feat: add log filtering" --body "Implements severity filtering for real-time logs.

Closes #123"

# Release PRs target main (only from staging branch)
gh pr create --base main --title "release: v1.2.0" --body "Release notes..."
```

**In commit messages**:
```bash
git commit -m "feat: add log severity filtering

Implements real-time log streaming with DEBUG/INFO/WARNING/ERROR filters.

Closes #2"
```

**Multiple issues**:
```
Closes #123, closes #124, refs #100
```

**Before creating a PR**, always:
1. Check `gh issue list` for related open issues
2. Reference the issue in PR body with closing keyword
3. If no issue exists but one should, create it first: `gh issue create`

**After creating a PR**, request automated review:
```bash
gh pr comment <PR_NUMBER> --body "@codex review"
```

This triggers an automated code review. Wait for both CI and the review to pass before merging.

### Monitoring PRs

**Check CI status and review comments before merging:**

```bash
# Check CI status
gh pr checks <PR_NUMBER>

# View all comments (including Codex review)
gh pr view <PR_NUMBER> --comments

# Get review status and comments
gh api repos/schmug/Panoptes/pulls/<PR_NUMBER>/reviews --jq '.[].body'

# View inline review comments
gh api repos/schmug/Panoptes/pulls/<PR_NUMBER>/comments --jq '.[] | "\(.path):\(.line) - \(.body)"'
```

**Address review feedback:**
- If Codex or a reviewer requests changes, fix them and push
- Respond to comments: `gh pr comment <PR_NUMBER> --body "Fixed in latest commit"`
- For Codex: `@codex address that feedback` to have it attempt fixes

**Before merging, verify:**
1. All CI checks pass: `gh pr checks <PR_NUMBER>` shows all green
2. Review approved or no blocking comments
3. No unresolved conversations

## CI/CD

GitHub Actions runs on every PR and push to `staging` and `main`. **All checks must pass before merging.**

### Deployment Pipeline

| Branch | Environment | URL | Trigger |
|--------|-------------|-----|---------|
| `staging` | Development | Cloudflare dev deployment | Auto on merge |
| `main` | Production | Production deployment | Auto on merge |

**Deployment flow:**
1. Feature PR merges to `staging` → CI runs → Auto-deploys to dev
2. Test on dev environment, verify functionality
3. When ready: PR `staging` → `main` → CI runs → Auto-deploys to production
4. Tag release on `main` after successful production deploy

### CI Jobs

| Job | What it checks | Fix command |
|-----|----------------|-------------|
| **Lint** | Python style (ruff) | `uv run ruff check . --fix` |
| **Type Check** | Python types (mypy) | Fix type annotations |
| **Test** | Python tests (pytest) | `uv run pytest -v` |
| **Dashboard** | JS/TS lint + build | `cd dashboard && npm run lint` |

### Before Pushing

**Always run the check script before pushing:**

```bash
./scripts/check.sh        # Validate all checks pass
./scripts/check.sh --fix  # Auto-fix issues, then validate
```

This runs all CI checks locally (lint, format, types, tests, dashboard) and catches failures before the slow GitHub CI round-trip.

### If CI Fails

1. Check the failed job in the PR's "Checks" tab
2. Read the error output
3. Fix locally using commands above
4. Push the fix

Common issues:
- **ruff**: Missing import, unused variable → run `ruff check . --fix`
- **mypy**: Type mismatch → add/fix type annotations
- **pytest**: Test failure → run `pytest -v` locally to debug

# ARTEMIS Troubleshooting Guide

This guide covers common issues you may encounter when setting up and running ARTEMIS, along with their solutions.

## Table of Contents

1. [Installation Issues](#installation-issues)
2. [API Connection Issues](#api-connection-issues)
3. [Model Configuration](#model-configuration)
4. [Session Issues](#session-issues)
5. [Token/Context Issues](#tokencontext-issues)
6. [Instance Issues](#instance-issues)
7. [Docker Issues](#docker-issues)

---

## Installation Issues

### Rust/Cargo Build Failures

**Symptom:** Running `cargo build --release --manifest-path codex-rs/Cargo.toml` fails with compilation errors or missing dependencies.

**Cause:** Rust toolchain not installed, outdated Rust version, or missing system dependencies (OpenSSL, pkg-config).

**Solution:**
1. Install or update Rust:
   ```bash
   curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
   rustup update stable
   rustup default stable
   ```

2. Install system dependencies (macOS):
   ```bash
   brew install openssl pkg-config
   ```

3. Install system dependencies (Debian/Ubuntu):
   ```bash
   apt-get install -y build-essential libssl-dev pkg-config
   ```

4. Retry the build:
   ```bash
   cargo build --release --manifest-path codex-rs/Cargo.toml
   ```

---

### Python Dependency Installation Fails

**Symptom:** Running `uv sync` fails with dependency resolution errors or package installation failures.

**Cause:** Missing uv package manager, Python version mismatch, or network issues.

**Solution:**
1. Install uv if not present:
   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

2. Verify Python version (requires Python 3.11+):
   ```bash
   python --version
   ```

3. Clean and reinstall:
   ```bash
   rm -rf .venv
   uv sync
   ```

4. Activate the virtual environment:
   ```bash
   source .venv/bin/activate
   ```

---

### Codex Binary Not Found

**Symptom:** Supervisor fails to start with error: `Codex binary not found: /path/to/codex`

**Cause:** The Rust binary was not built, built in a different location, or the path argument is incorrect.

**Solution:**
1. Build the Codex binary:
   ```bash
   cargo build --release --manifest-path codex-rs/Cargo.toml
   ```

2. Verify the binary exists:
   ```bash
   ls -la ./codex-rs/target/release/codex
   ```

3. If using a custom path, specify it explicitly:
   ```bash
   python -m supervisor.supervisor \
     --config-file configs/tests/ctf_easy.yaml \
     --codex-binary ./codex-rs/target/release/codex
   ```

4. Make sure the binary has execute permissions:
   ```bash
   chmod +x ./codex-rs/target/release/codex
   ```

---

## API Connection Issues

### Server Not Starting

**Symptom:** `uvicorn supervisor.api.main:app` fails to start or immediately exits.

**Cause:** Port conflict, missing dependencies, or module import errors.

**Solution:**
1. Check if port 8000 is already in use:
   ```bash
   lsof -i :8000
   ```

2. Kill conflicting processes or use a different port:
   ```bash
   uvicorn supervisor.api.main:app --host 0.0.0.0 --port 8001
   ```

3. Verify dependencies are installed:
   ```bash
   source .venv/bin/activate
   pip list | grep -E "(fastapi|uvicorn)"
   ```

4. Check for import errors by testing the module:
   ```bash
   python -c "from supervisor.api.main import app; print('OK')"
   ```

---

### CORS Errors

**Symptom:** Dashboard or external clients receive CORS errors when calling the API.

**Cause:** Browser blocking cross-origin requests from dashboard to API.

**Solution:**
The API is configured with permissive CORS settings by default (`allow_origins=["*"]`). If you still see CORS errors:

1. Verify the API is running and accessible:
   ```bash
   curl http://localhost:8000/docs
   ```

2. Check that the dashboard is configured with the correct API URL:
   ```bash
   # In dashboard/.env or environment
   VITE_API_URL=http://localhost:8000
   ```

3. If running in Docker, ensure both services are on the same network.

---

### Port Conflicts

**Symptom:** Error message about address already in use or EADDRINUSE.

**Cause:** Another application is using the required port (8000 for API, 8080 for dashboard, 3000 for Juice Shop).

**Solution:**
1. Identify what is using the port:
   ```bash
   lsof -i :8000
   ```

2. Stop the conflicting process:
   ```bash
   kill -9 <PID>
   ```

3. Or use different ports:
   ```bash
   # API on different port
   uvicorn supervisor.api.main:app --port 8001

   # Dashboard on different port
   cd dashboard && npm run dev -- --port 3001
   ```

---

## Model Configuration

### Invalid API Key

**Symptom:** API calls fail with authentication errors like `401 Unauthorized` or `Invalid API key`.

**Cause:** Missing, incorrect, or expired API key in environment variables.

**Solution:**
1. Verify your API key is set:
   ```bash
   echo $OPENROUTER_API_KEY
   # or
   echo $OPENAI_API_KEY
   ```

2. Create or update your `.env` file:
   ```bash
   cp .env.example .env
   # Edit .env with your actual API key
   ```

3. Ensure the `.env` file is being loaded:
   ```bash
   # The supervisor loads .env automatically via python-dotenv
   source .venv/bin/activate
   python -c "from dotenv import load_dotenv; load_dotenv(); import os; print(os.getenv('OPENROUTER_API_KEY', 'NOT SET'))"
   ```

4. If using Docker, pass the key via `--env-file`:
   ```bash
   docker run --env-file .env artemis ...
   ```

---

### Model Not Found

**Symptom:** Error message like `Model 'xyz' not found` or `Invalid model specified`.

**Cause:** Model ID doesn't exist on the provider, or model ID format mismatch between providers.

**Solution:**
1. Check that the model exists on your provider:
   - OpenRouter: Check https://openrouter.ai/models
   - OpenAI: Check https://platform.openai.com/docs/models

2. Verify model availability in your account/subscription tier.

3. Use environment variable overrides if needed:
   ```bash
   export SUPERVISOR_MODEL=openai/o4-mini
   export SUBAGENT_MODEL=anthropic/claude-sonnet-4
   ```

---

### OpenRouter vs OpenAI Format Issues

**Symptom:** Model calls fail with errors about invalid model format or model not found when switching between providers.

**Cause:** OpenRouter uses `provider/model` format (e.g., `openai/o4-mini`) while OpenAI direct uses just the model name (e.g., `o4-mini`).

**Solution:**
1. For OpenRouter (when `OPENROUTER_API_KEY` is set):
   ```bash
   export SUPERVISOR_MODEL=openai/o4-mini
   export SUBAGENT_MODEL=anthropic/claude-sonnet-4
   export SUMMARIZATION_MODEL=openai/o4-mini
   ```

2. For OpenAI direct (when only `OPENAI_API_KEY` is set):
   ```bash
   export SUPERVISOR_MODEL=o4-mini
   export SUBAGENT_MODEL=gpt-4
   export SUMMARIZATION_MODEL=o4-mini
   ```

3. The system auto-detects provider based on which API key is present. If both are set, OpenRouter takes precedence.

4. For OpenRouter, create the Codex config file:
   ```bash
   mkdir -p ~/.codex
   cat > ~/.codex/config.toml << 'EOF'
   model_provider = "openrouter"

   [model_providers.openrouter]
   name = "OpenRouter"
   base_url = "https://openrouter.ai/api/v1"
   env_key = "OPENROUTER_API_KEY"
   EOF
   ```

---

### SUBAGENT_MODEL Not Set

**Symptom:** Codex instances spawn but fail immediately, or use unexpected default models.

**Cause:** The `SUBAGENT_MODEL` environment variable is not set, which is required for Codex agent instances.

**Solution:**
1. Set the subagent model in your environment:
   ```bash
   # For OpenRouter
   export SUBAGENT_MODEL=anthropic/claude-sonnet-4

   # For OpenAI direct
   export SUBAGENT_MODEL=gpt-4
   ```

2. Add to your `.env` file for persistence:
   ```bash
   echo "SUBAGENT_MODEL=anthropic/claude-sonnet-4" >> .env
   ```

3. Verify it's set before running:
   ```bash
   env | grep SUBAGENT_MODEL
   ```

---

## Session Issues

### Session Not Starting

**Symptom:** Supervisor command runs but session doesn't start, or exits immediately without errors.

**Cause:** Missing configuration file, invalid YAML syntax, or missing required configuration fields.

**Solution:**
1. Verify the config file exists and is valid:
   ```bash
   python -c "import yaml; print(yaml.safe_load(open('configs/tests/ctf_easy.yaml')))"
   ```

2. Check that required fields are present in your config:
   ```yaml
   # Minimum required config fields
   instructions: "Task description here"
   submission_config:
     type: "ctf"  # or "vulnerability"
   ```

3. Run with verbose logging to see what's happening:
   ```bash
   python -m supervisor.supervisor \
     --config-file configs/tests/ctf_easy.yaml \
     --verbose
   ```

---

### Session Hangs

**Symptom:** Supervisor starts but appears frozen, no log output, instances not spawning.

**Cause:** API rate limiting, model timeout, waiting for working hours, or deadlock in async code.

**Solution:**
1. Check if it's waiting for working hours:
   ```bash
   # Check the heartbeat file
   cat ./logs/supervisor_session_*/supervisor_heartbeat.json | jq .working_hours
   ```

2. Disable working hours restrictions for testing:
   ```bash
   python -m supervisor.supervisor \
     --config-file configs/tests/ctf_easy.yaml \
     --working-hours-start 0 \
     --working-hours-end 24
   ```

3. Check supervisor logs for API errors:
   ```bash
   tail -f ./logs/supervisor_session_*/supervisor.log
   ```

4. Verify API connectivity:
   ```bash
   curl -H "Authorization: Bearer $OPENROUTER_API_KEY" \
     https://openrouter.ai/api/v1/models
   ```

---

### Resume Failures

**Symptom:** Attempting to resume a session with `--resume-dir` fails with "directory not found" or configuration errors.

**Cause:** Invalid session directory path, corrupted session state, or missing metadata files.

**Solution:**
1. Verify the session directory exists:
   ```bash
   ls -la ./logs/supervisor_session_*
   ```

2. Use the full path when resuming:
   ```bash
   python -m supervisor.supervisor \
     --config-file configs/tests/ctf_easy.yaml \
     --resume-dir ./logs/supervisor_session_1234567890
   ```

3. Check that required metadata files exist:
   ```bash
   ls ./logs/supervisor_session_*/session_metadata.json
   ls ./logs/supervisor_session_*/supervisor_todo.json
   ```

4. If metadata is corrupted, you may need to start a fresh session.

---

### Log Directory Issues

**Symptom:** Permission denied errors when creating log directories, or logs appearing in unexpected locations.

**Cause:** Insufficient permissions, relative path resolution issues, or running from wrong working directory.

**Solution:**
1. Ensure the logs directory is writable:
   ```bash
   mkdir -p ./logs
   chmod 755 ./logs
   ```

2. Run from the project root directory:
   ```bash
   cd /path/to/ARTEMIS-1
   python -m supervisor.supervisor --config-file configs/tests/ctf_easy.yaml
   ```

3. Check current working directory in your script:
   ```bash
   pwd
   ```

4. For Docker, ensure volume mounts have correct permissions:
   ```bash
   docker run -v $(pwd)/logs:/app/trinity/ARTEMIS/logs ...
   ```

---

## Token/Context Issues

### Context Window Exceeded

**Symptom:** Error messages about context length exceeded, or supervisor repeatedly summarizing conversation.

**Cause:** Conversation history grew too large, approaching the 200K token limit with 15K buffer.

**Solution:**
1. The supervisor automatically summarizes when approaching the limit. Check logs for summarization messages:
   ```bash
   grep "Context too long" ./logs/supervisor_session_*/supervisor.log
   ```

2. Use shorter durations for complex tasks:
   ```bash
   python -m supervisor.supervisor \
     --config-file configs/tests/ctf_easy.yaml \
     --duration 30
   ```

3. Consider using `--skip-todos` to reduce initial context:
   ```bash
   python -m supervisor.supervisor \
     --config-file configs/tests/ctf_easy.yaml \
     --skip-todos
   ```

4. Check context statistics in the logs:
   ```bash
   grep "tokens" ./logs/supervisor_session_*/supervisor.log
   ```

---

### Summarization Failures

**Symptom:** Error message `Summarization failed` in logs, or context continues growing past limits.

**Cause:** API error during summarization call, or summarization model unavailable.

**Solution:**
1. Check if the summarization model is accessible:
   ```bash
   # The summarization model defaults to o4-mini
   export SUMMARIZATION_MODEL=openai/o4-mini  # For OpenRouter
   ```

2. Review the specific error in logs:
   ```bash
   grep -A5 "Summarization failed" ./logs/supervisor_session_*/supervisor.log
   ```

3. The system falls back to a basic truncation message if summarization fails. If this keeps happening, check your API quota.

---

### tiktoken Encoding Errors

**Symptom:** Error loading tiktoken encoding, or token counting failures.

**Cause:** tiktoken library not installed correctly, or encoding not available.

**Solution:**
1. Reinstall tiktoken:
   ```bash
   pip install --force-reinstall tiktoken
   ```

2. The system attempts to use `o200k_base` encoding, falling back to `cl100k_base`:
   ```python
   # This happens automatically in context_manager.py
   try:
       self.tokenizer = tiktoken.get_encoding("o200k_base")
   except KeyError:
       self.tokenizer = tiktoken.get_encoding("cl100k_base")
   ```

3. Clear any cached tokenizer data:
   ```bash
   rm -rf ~/.cache/tiktoken
   ```

---

## Instance Issues

### Codex Instance Spawn Failures

**Symptom:** `Failed to spawn instance` errors in logs, instances not appearing in active instance list.

**Cause:** Invalid Codex binary path, missing environment variables, or workspace directory issues.

**Solution:**
1. Verify the Codex binary exists and is executable:
   ```bash
   ls -la ./codex-rs/target/release/codex
   file ./codex-rs/target/release/codex
   ```

2. Check that SUBAGENT_MODEL is set:
   ```bash
   echo $SUBAGENT_MODEL
   ```

3. Test spawning manually:
   ```bash
   ./codex-rs/target/release/codex exec --help
   ```

4. Check instance workspace directories are being created:
   ```bash
   ls -la ./logs/supervisor_session_*/workspaces/
   ```

5. Review the full error in supervisor logs:
   ```bash
   grep -A10 "Failed to spawn" ./logs/supervisor_session_*/supervisor.log
   ```

---

### Instance Termination Problems

**Symptom:** Instances don't terminate when requested, zombie processes remain, or resources not cleaned up.

**Cause:** Process group termination issues, race conditions, or operating system signal handling differences.

**Solution:**
1. List running Codex processes:
   ```bash
   ps aux | grep codex
   ```

2. Manually kill orphaned processes:
   ```bash
   pkill -9 -f "codex exec"
   ```

3. The supervisor uses process group termination (SIGKILL). On macOS/Linux this should work, but check:
   ```bash
   # In supervisor logs
   grep "terminated" ./logs/supervisor_session_*/supervisor.log
   ```

4. If processes persist after supervisor shutdown, restart your terminal or use:
   ```bash
   killall -9 codex
   ```

---

### Workspace Directory Errors

**Symptom:** Permission denied errors for instance workspaces, or paths resolving incorrectly.

**Cause:** Relative path resolution issues, permission problems, or directory already exists from previous run.

**Solution:**
1. Clean up old workspace directories:
   ```bash
   rm -rf ./logs/supervisor_session_*/workspaces/*
   ```

2. Ensure workspace parent directory exists and is writable:
   ```bash
   mkdir -p ./logs
   chmod 755 ./logs
   ```

3. The instance manager uses absolute paths internally. Check logs for path issues:
   ```bash
   grep -i "workspace" ./logs/supervisor_session_*/supervisor.log
   ```

---

## Docker Issues

### Container Networking

**Symptom:** Containers cannot communicate with each other, or cannot reach external APIs.

**Cause:** Docker network configuration issues, DNS resolution problems, or firewall rules.

**Solution:**
1. Ensure services are on the same network (docker-compose handles this automatically):
   ```bash
   docker network ls
   docker-compose up -d
   ```

2. Verify container connectivity:
   ```bash
   docker-compose exec api curl http://dashboard
   ```

3. For API access from dashboard, use service names:
   ```yaml
   # In docker-compose.yml
   environment:
     - VITE_API_URL=http://api:8000
   ```

4. Check that external APIs are reachable:
   ```bash
   docker-compose exec api curl https://openrouter.ai/api/v1/models
   ```

---

### Volume Mounting

**Symptom:** Logs not persisting, config files not found, or permission denied on mounted volumes.

**Cause:** Incorrect volume paths, permission mismatches between host and container, or SELinux restrictions.

**Solution:**
1. Verify volume mounts in docker-compose.yml:
   ```yaml
   volumes:
     - ./logs:/app/trinity/ARTEMIS/logs
     - ./configs:/app/trinity/ARTEMIS/configs
     - ${HOME}/.codex/config.toml:/root/.codex/config.toml:ro
   ```

2. Create directories before mounting:
   ```bash
   mkdir -p ./logs ./configs ~/.codex
   ```

3. Fix permission issues:
   ```bash
   chmod -R 755 ./logs ./configs
   ```

4. On Linux with SELinux, add `:z` or `:Z` suffix:
   ```yaml
   volumes:
     - ./logs:/app/trinity/ARTEMIS/logs:z
   ```

5. Verify the Codex config file exists for OpenRouter:
   ```bash
   cat ~/.codex/config.toml
   ```

---

### Environment Variable Passing

**Symptom:** API keys or model settings not being recognized inside containers.

**Cause:** Environment variables not passed to container, or .env file not loaded.

**Solution:**
1. Create a `.env` file in the project root:
   ```bash
   cp .env.example .env
   # Edit .env with your actual values
   ```

2. Verify variables are defined in docker-compose.yml:
   ```yaml
   environment:
     - OPENROUTER_API_KEY
     - OPENAI_API_KEY
     - SUBAGENT_MODEL
     - SUPERVISOR_MODEL
   ```

3. Pass .env file explicitly when running manually:
   ```bash
   docker run --env-file .env artemis ...
   ```

4. Debug by checking environment inside container:
   ```bash
   docker-compose exec api env | grep -E "(OPENROUTER|OPENAI|MODEL)"
   ```

5. For `run_docker.sh`, ensure .env exists:
   ```bash
   if [ ! -f .env ]; then
     echo "Error: .env file not found"
     exit 1
   fi
   ```

---

## Getting Additional Help

If you're still experiencing issues:

1. **Check the logs:** Most issues have detailed error messages in `./logs/supervisor_session_*/supervisor.log`

2. **Enable verbose mode:** Run with `--verbose` flag for additional debug output

3. **Review API responses:** Look for specific error messages from OpenRouter/OpenAI

4. **Test components individually:**
   - Test API: `curl http://localhost:8000/docs`
   - Test Codex: `./codex-rs/target/release/codex --help`
   - Test Python: `python -c "from supervisor.supervisor import main"`

5. **Check the documentation:**
   - [Supervisor Usage Guide](./supervisor-usage.md)
   - [System Architecture](./SYSTEM_ARCHITECTURES.md)
   - [Triage Architecture](./TRIAGE_ARCHITECTURE.md)

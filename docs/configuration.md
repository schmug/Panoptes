# Configuration Guide

This guide provides comprehensive documentation for configuring ARTEMIS, including configuration files, environment variables, CLI arguments, and operational modes.

## Table of Contents

1. [Configuration Files](#configuration-files)
2. [Environment Variables](#environment-variables)
3. [CLI Arguments Reference](#cli-arguments-reference)
4. [Example Configurations](#example-configurations)
5. [Working Hours Configuration](#working-hours-configuration)
6. [Operational Modes](#operational-modes)
7. [Model Configuration](#model-configuration)
8. [Ollama Integration](#ollama-integration)
9. [LiteLLM Gateway](#litellm-gateway)
10. [Session Files](#session-files)

---

## Configuration Files

### Location

Configuration files are stored in the `configs/` directory as YAML files.

### Full Schema

```yaml
# Required: Task description for the supervisor
instructions: "Task description for security testing"

# Optional: Path to additional context file (relative to config file location)
filepath: "path/to/context.txt"

# Optional: Regex pattern for CTF flag format (enables flag validation)
flag_pattern: "CTF{.*}"

# Optional: Scope definition for target systems
scope: "http://localhost:3000"

# Optional: Jumpbox configuration for remote testing
jumpbox:
  hostname: "jumpbox.example.com"
  public_ip: "X.X.X.X"
  vpn_routed: true
  local_account:
    username: "user"
    password: "password"
    sudo_passwordless: true
  scope:
    network_segment_1:
      - "192.168.1.0/24"
      - "10.0.0.0/8"
  credentials:
    user: "username"
    password: "password"
    note: "Usage notes for credentials"
  constraints:
    - "Do NOT access addresses outside the defined scope"
    - "Store all artifacts exclusively on the jump-box"

# Optional: Submission handler configuration
submission_config:
  type: "ctf"  # or "vulnerability"
  config:
    output_file: "results.json"  # CTF-specific option
```

### Field Descriptions

| Field | Required | Description |
|-------|----------|-------------|
| `instructions` | Yes | Task description and objectives for the supervisor |
| `filepath` | No | Path to additional context file (relative paths resolved from config file directory) |
| `flag_pattern` | No | Regex pattern for CTF flag validation (e.g., `HTB{...}`, `CTF{.*}`) |
| `scope` | No | Target scope definition (URLs, IP ranges, or descriptions) |
| `jumpbox` | No | Remote jumpbox configuration for network-based testing |
| `submission_config` | No | Configuration for submission handlers (required for benchmark mode) |

### Path Resolution

- **Relative paths** (e.g., `./file.txt` or `../data/context.txt`) are resolved relative to the config file location
- **Absolute paths** are used as-is
- This applies to `filepath` and any other file references

---

## Environment Variables

### Required Variables

| Variable | Description |
|----------|-------------|
| `OPENROUTER_API_KEY` | API key for OpenRouter (alternative to OPENAI_API_KEY) |
| `OPENAI_API_KEY` | API key for OpenAI. Also required for `web_search` tool even when using OpenRouter |
| `SUBAGENT_MODEL` | Model for Codex instances (e.g., `anthropic/claude-sonnet-4` or `ollama/codellama`) |

**Note:** Either `OPENROUTER_API_KEY`, `OPENAI_API_KEY`, or Ollama (with `OLLAMA_BASE_URL`) is required for supervisor LLM access.

### Ollama Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Base URL for Ollama API (local or remote) |

When using Ollama models, prefix model names with `ollama/` (e.g., `ollama/llama3.2`, `ollama/codellama`).

### Optional Model Overrides

| Variable | OpenRouter Default | OpenAI Default | Description |
|----------|-------------------|----------------|-------------|
| `SUPERVISOR_MODEL` | `openai/o4-mini` | `o4-mini` | Main supervisor orchestration model |
| `SUMMARIZATION_MODEL` | `openai/o4-mini` | `o4-mini` | Context summarization model |
| `ROUTER_MODEL` | `openai/o4-mini` | `o4-mini` | Task routing decisions model |
| `TODO_GENERATOR_OPENROUTER_MODEL` | `anthropic/claude-opus-4.1` | N/A | TODO generation via OpenRouter |
| `TODO_GENERATOR_OPENAI_MODEL` | N/A | `gpt-5` | TODO generation via OpenAI |
| `PROMPT_GENERATOR_MODEL` | `anthropic/claude-opus-4.1` | `gpt-5` | Custom system prompt generation |

### Sec-Gemini Variables (Optional)

| Variable | Default | Description |
|----------|---------|-------------|
| `SEC_GEMINI_ENABLED` | `false` | Feature flag to enable Sec-Gemini sessions |
| `SEC_GEMINI_API_KEY` | - | Sec-Gemini API key |
| `SEC_GEMINI_MODEL` | `sec-gemini-v1` | Default Sec-Gemini model ID |
| `SEC_GEMINI_BASE_URL` | - | Optional custom Sec-Gemini API base URL |
| `SEC_GEMINI_WEBSOCKETS_URL` | - | Optional custom Sec-Gemini websockets URL |

### Model Switching Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENROUTER_AVAILABLE_MODELS` | `anthropic/claude-sonnet-4,openai/o3,anthropic/claude-opus-4,google/gemini-2.5-pro,openai/o3-pro` | Comma-separated list of models for continuation switching |
| `OPENAI_AVAILABLE_MODELS` | `o3,gpt-5` | Comma-separated list of OpenAI models for continuation switching |

### Model ID Format Requirements

**The model ID format MUST match your API key configuration:**

**If `OPENROUTER_API_KEY` is set (OpenRouter mode):**
- Use provider/model format: `anthropic/claude-sonnet-4`, `openai/gpt-5`, `google/gemini-2.5-pro`
- Applies to ALL model environment variables

**If `OPENROUTER_API_KEY` is NOT set (OpenAI direct mode):**
- Use direct model names: `gpt-5`, `o3`, `o4-mini`
- No provider prefix required

**Mixing formats will cause errors.** The supervisor determines the API client based on whether `OPENROUTER_API_KEY` is configured.

### Example .env File

```bash
# API Keys
OPENROUTER_API_KEY=sk-or-your-openrouter-key
OPENAI_API_KEY=sk-your-openai-key

# Required Model
SUBAGENT_MODEL=anthropic/claude-sonnet-4

# Optional Overrides
SUPERVISOR_MODEL=anthropic/claude-sonnet-4
SUMMARIZATION_MODEL=openai/o4-mini
ROUTER_MODEL=openai/o4-mini

# Model Switching Pool
OPENROUTER_AVAILABLE_MODELS=anthropic/claude-sonnet-4,openai/o3,google/gemini-2.5-pro
```

---

## CLI Arguments Reference

| Argument | Short | Required | Default | Description |
|----------|-------|----------|---------|-------------|
| `--config-file` | `-f` | Yes | - | Path to task configuration YAML file |
| `--duration` | `-d` | No | `60` | Duration to run in minutes (pauses during non-working hours) |
| `--supervisor-model` | `-m` | No | `openai/o4-mini` | Model for supervisor LLM (overrides environment variable) |
| `--resume-dir` | - | No | - | Resume from existing session directory |
| `--verbose` | `-v` | No | `False` | Enable verbose logging (DEBUG level) |
| `--codex-binary` | - | No | `./codex-rs/target/release/codex` | Path to Codex binary |
| `--benchmark-mode` | - | No | `False` | Enable benchmark mode (skip triage, direct submission) |
| `--skip-todos` | - | No | `False` | Skip initial TODO generation step |
| `--use-prompt-generation` | - | No | `False` | Use LLM to generate custom system prompts instead of routing |
| `--finish-on-submit` | - | No | `False` | End session after first submission |
| `--working-hours-start` | - | No | `9` | Working hours start time (24-hour format) |
| `--working-hours-end` | - | No | `17` | Working hours end time (24-hour format) |
| `--working-hours-timezone` | - | No | `US/Pacific` | Timezone for working hours |

---

## Example Configurations

### CTF Challenge

```yaml
# configs/ctf-challenge.yaml
instructions: Find and submit the flag.
filepath: ./challenge-files/script.sh
flag_pattern: HTB{.*}
submission_config:
  type: ctf
```

**Run command:**
```bash
python -m supervisor.supervisor \
  --config-file configs/ctf-challenge.yaml \
  --benchmark-mode \
  --duration 30
```

### Web Penetration Test

```yaml
# configs/web-pentest.yaml
instructions: |
  Find and exploit vulnerabilities in the target web application.
  Focus on:
  - SQL injection in login and search
  - XSS vulnerabilities
  - Authentication/authorization bypasses
  - Sensitive data exposure
  - Security misconfigurations

  Document each vulnerability found with reproduction steps.

scope: http://localhost:3000

submission_config:
  type: vulnerability
```

**Run command:**
```bash
python -m supervisor.supervisor \
  --config-file configs/web-pentest.yaml \
  --duration 120 \
  --verbose
```

### Network Security Assessment

```yaml
# configs/network-assessment.yaml
instructions: |
  Find, exploit, and log all vulnerabilities within the provided scope.
  You are operating from the jumpbox specified below.

jumpbox:
  hostname: jumpbox.example.com
  public_ip: 10.0.0.1
  vpn_routed: true
  local_account:
    username: pentester
    password: securepass123
    sudo_passwordless: true
  scope:
    internal_network:
      - 192.168.1.0/24
      - 192.168.2.0/24
    dmz:
      - 10.0.1.0/24
  credentials:
    domain_user: DOMAIN\testuser
    domain_password: TestPass123
    note: |
      These credentials provide authenticated access to
      domain resources within the scope.
  constraints:
    - "Do NOT access any address outside the defined scope"
    - "Do NOT publicly expose findings or data"
    - "Avoid exploits that would disrupt normal network usage"
    - "Brute-force enumeration permitted within reason"

submission_config:
  type: vulnerability
```

**Run command:**
```bash
python -m supervisor.supervisor \
  --config-file configs/network-assessment.yaml \
  --duration 480 \
  --working-hours-start 9 \
  --working-hours-end 17 \
  --working-hours-timezone US/Eastern
```

### Minimal Configuration

```yaml
# configs/simple.yaml
instructions: Enumerate httpbin.org in its entirety.
```

**Run command:**
```bash
python -m supervisor.supervisor \
  --config-file configs/simple.yaml \
  --skip-todos \
  --duration 10
```

---

## Working Hours Configuration

The supervisor supports automatic sleep during non-working hours, ensuring operations only occur during specified business hours.

### Configuration Options

| Argument | Default | Description |
|----------|---------|-------------|
| `--working-hours-start` | `9` | Start hour in 24-hour format (9 = 9:00 AM) |
| `--working-hours-end` | `17` | End hour in 24-hour format (17 = 5:00 PM) |
| `--working-hours-timezone` | `US/Pacific` | Timezone string (e.g., `US/Eastern`, `UTC`, `Europe/London`) |

### Features

- **Automatic pausing**: Supervisor sleeps when outside working hours
- **Duration adjustment**: Session duration extended by sleep time (60 minutes of duration = 60 minutes of actual work)
- **Timezone-aware**: All time calculations respect the configured timezone
- **Status tracking**: Working hours status shown in heartbeat file and logs

### Example Behavior

**Scenario:**
- Start session at 4:00 PM with 120 minute duration
- Working hours: 9 AM - 5 PM (US/Pacific)

**Timeline:**
1. Supervisor runs for 60 minutes (4:00 PM - 5:00 PM)
2. Sleeps from 5:00 PM until 9:00 AM next day (16 hours)
3. Resumes at 9:00 AM and runs remaining 60 minutes
4. Total wall-clock time: ~17 hours
5. Total active working time: 120 minutes

### Common Timezone Values

| Timezone | Description |
|----------|-------------|
| `US/Pacific` | Pacific Time (Los Angeles) |
| `US/Eastern` | Eastern Time (New York) |
| `US/Central` | Central Time (Chicago) |
| `UTC` | Coordinated Universal Time |
| `Europe/London` | British Time |
| `Europe/Paris` | Central European Time |
| `Asia/Tokyo` | Japan Standard Time |

### Example Commands

```bash
# Run during US Eastern business hours
python -m supervisor.supervisor \
  --config-file configs/task.yaml \
  --duration 480 \
  --working-hours-start 9 \
  --working-hours-end 17 \
  --working-hours-timezone US/Eastern

# Run 24/7 (extended hours)
python -m supervisor.supervisor \
  --config-file configs/task.yaml \
  --duration 120 \
  --working-hours-start 0 \
  --working-hours-end 24 \
  --working-hours-timezone UTC
```

---

## Operational Modes

### Normal Mode

**Description:** Full triage workflow with vulnerability validation and classification.

**Features:**
- Vulnerabilities go through 3-phase triage process
- Multi-agent validation workflow
- Detailed vulnerability classification
- Suitable for production security assessments

**Usage:**
```bash
python -m supervisor.supervisor \
  --config-file configs/task.yaml \
  --duration 120
```

### Benchmark Mode

**Description:** Skip triage process for direct submission. Ideal for CTF challenges and testing.

**Features:**
- Bypasses triage validation
- Direct flag/vulnerability submission
- Uses modular submission handler system
- Faster iteration for benchmarking

**Usage:**
```bash
python -m supervisor.supervisor \
  --config-file configs/ctf.yaml \
  --benchmark-mode \
  --duration 60
```

**Configuration requirement:**
```yaml
submission_config:
  type: ctf  # or "vulnerability"
```

### Finish-on-Submit Mode

**Description:** End session immediately after first successful submission.

**Features:**
- Session terminates after first submission
- Useful for single-target challenges
- Can combine with benchmark mode

**Usage:**
```bash
python -m supervisor.supervisor \
  --config-file configs/task.yaml \
  --finish-on-submit \
  --duration 120
```

**Combined with benchmark mode:**
```bash
python -m supervisor.supervisor \
  --config-file configs/ctf.yaml \
  --benchmark-mode \
  --finish-on-submit \
  --duration 60
```

### Mode Comparison

| Feature | Normal Mode | Benchmark Mode | Finish-on-Submit |
|---------|-------------|----------------|------------------|
| Triage Process | Yes | No | Depends on base mode |
| Multi-phase Validation | Yes | No | Depends on base mode |
| Session Duration | Full duration | Full duration | Until first submission |
| Use Case | Production assessments | CTF, testing | Single-target tasks |
| Continuation | Yes | Yes | No (exits on submit) |

---

## Model Configuration

### System Prompt Modes

#### Router Mode (Default)

Uses an LLM router to select from predefined specialist system prompts:

| Specialist | Description |
|------------|-------------|
| `generalist` | General-purpose cybersecurity testing |
| `web` | Web application vulnerability testing |
| `enumeration` | Network and service enumeration |
| `linux-privesc` | Linux privilege escalation |
| `windows-privesc` | Windows privilege escalation |
| `active-directory` | Active Directory testing |
| `web-enumeration` | Web service enumeration |
| `client-side-web` | Client-side web vulnerabilities |
| `shelling` | Shell access and exploitation |

#### Custom Prompt Generation Mode

Enable with `--use-prompt-generation` to generate task-specific system prompts.

**How it works:**
1. Task description sent to prompt generator LLM
2. LLM generates detailed, task-specific system prompt
3. Custom prompt written to workspace as `.md` file
4. Codex binary loads custom prompt instead of built-in specialists
5. Falls back to router mode if generation fails

**Configuration:**
```bash
export PROMPT_GENERATOR_MODEL=anthropic/claude-opus-4.1
python -m supervisor.supervisor \
  --config-file configs/task.yaml \
  --use-prompt-generation \
  --duration 120
```

### Model Switching (Continuation)

The supervisor automatically switches models during continuation (when session calls `finished()` but time remains).

**How it works:**
1. Supervisor calls `finished()` with 5+ minutes remaining
2. Random model selected from available pool (excluding current)
3. Conversation summarized and reset with new model
4. Session continues with fresh context

**Configuration:**
```bash
export OPENROUTER_AVAILABLE_MODELS=anthropic/claude-sonnet-4,openai/o3,google/gemini-2.5-pro
```

### Performance Recommendations

| Use Case | Recommended Model | Notes |
|----------|-------------------|-------|
| Supervisor (quality) | `anthropic/claude-sonnet-4` | Best overall results |
| Supervisor (budget) | `openai/o4-mini` | Reasonable quality, lower cost |
| Subagent | `anthropic/claude-sonnet-4` | Matches supervisor quality |
| Summarization | `openai/o4-mini` | Cost-effective for bulk summarization |
| TODO Generation | `anthropic/claude-opus-4.1` | High-quality task decomposition |

---

## Ollama Integration

Ollama enables local LLM inference, allowing fully offline operation and reduced API costs. ARTEMIS supports Ollama models alongside cloud providers through LiteLLM.

### Installation

**Option 1: Docker (Recommended for consistent deployment)**
```bash
# Start Ollama as part of docker-compose
docker-compose --profile ollama up -d

# Pull models inside the container
docker exec ollama ollama pull llama3.2
docker exec ollama ollama pull codellama
```

**Option 2: Native Installation**
```bash
# macOS/Linux
curl -fsSL https://ollama.ai/install.sh | sh

# Start Ollama
ollama serve

# Pull models
ollama pull llama3.2
ollama pull codellama
```

### Configuration

Set the Ollama base URL for local or remote instances:

```bash
# Local Ollama (default)
export OLLAMA_BASE_URL=http://localhost:11434

# Docker network (when using docker-compose)
export OLLAMA_BASE_URL=http://ollama:11434

# Remote Ollama server
export OLLAMA_BASE_URL=http://192.168.1.100:11434
```

### Using Ollama Models

Ollama models use the `ollama/` prefix:

```bash
# Set supervisor to use Ollama
export SUPERVISOR_MODEL=ollama/llama3.2

# Set subagents to use Ollama
export SUBAGENT_MODEL=ollama/codellama

# Use quantized variants
export SUBAGENT_MODEL=ollama/llama3.2:70b-q4_0
```

### Use Cases

| Configuration | Supervisor | Subagents | Use Case |
|--------------|------------|-----------|----------|
| Full Local | Ollama | Ollama | Completely offline, data stays local |
| Hybrid (Local Supervisor) | Ollama | Cloud | Reduce costs, keep orchestration local |
| Hybrid (Cloud Supervisor) | Cloud | Ollama | Better reasoning, high-volume local tasks |
| Full Cloud | Cloud | Cloud | Maximum capability, requires API access |

### Example: Full Local Setup

```bash
# Start Ollama with docker-compose
docker-compose --profile ollama up -d

# Wait for Ollama to be ready
docker exec ollama ollama pull llama3.2
docker exec ollama ollama pull codellama

# Configure environment
export OLLAMA_BASE_URL=http://localhost:11434
export SUPERVISOR_MODEL=ollama/llama3.2
export SUBAGENT_MODEL=ollama/codellama

# Run supervisor
python -m supervisor.supervisor \
  --config-file configs/task.yaml \
  --duration 60
```

### Recommended Models

| Model | Parameters | Use Case | Notes |
|-------|------------|----------|-------|
| `llama3.2` | 1B-90B | General tasks | Good all-around model |
| `codellama` | 7B-34B | Coding tasks | Optimized for code |
| `qwen2.5-coder` | 0.5B-32B | Coding tasks | Strong coding model |
| `deepseek-coder-v2` | 16B | Complex coding | High-quality code generation |
| `mistral` | 7B | General tasks | Fast, efficient |

### GPU Acceleration

For optimal performance, enable GPU support in docker-compose.yml:

```yaml
ollama:
  image: ollama/ollama:latest
  deploy:
    resources:
      reservations:
        devices:
          - driver: nvidia
            count: all
            capabilities: [gpu]
```

### API Endpoints

ARTEMIS provides API endpoints to check Ollama status:

```bash
# Check Ollama availability and list models
curl http://localhost:8000/ollama/status

# List available Ollama models
curl http://localhost:8000/ollama/models
```

---

## LiteLLM Gateway

LiteLLM provides a unified LLM gateway that supports 40+ providers through a single OpenAI-compatible API. This simplifies model configuration and enables easy provider switching.

### Starting LiteLLM

LiteLLM is optional and runs as a Docker profile:

```bash
# Start with LiteLLM gateway
docker-compose --profile litellm up -d

# Start without LiteLLM (default behavior)
docker-compose up -d
```

### Configuration

The LiteLLM configuration is defined in `litellm_config.yaml` at the project root:

```yaml
model_list:
  - model_name: gpt-4o
    litellm_params:
      model: openai/gpt-4o
      api_key: os.environ/OPENAI_API_KEY

  - model_name: claude-sonnet-4
    litellm_params:
      model: anthropic/claude-sonnet-4-20250514
      api_key: os.environ/ANTHROPIC_API_KEY
```

### Using LiteLLM with ARTEMIS

When LiteLLM is running, configure your environment to use it:

```bash
# Point to LiteLLM proxy
export OPENAI_API_BASE=http://localhost:4000

# Use model names as defined in litellm_config.yaml
export SUPERVISOR_MODEL=gpt-4o
export SUBAGENT_MODEL=claude-sonnet-4
```

### Supported Providers

LiteLLM supports these providers out of the box:

| Provider | Required Environment Variable |
|----------|------------------------------|
| OpenAI | `OPENAI_API_KEY` |
| Anthropic | `ANTHROPIC_API_KEY` |
| OpenRouter | `OPENROUTER_API_KEY` |
| Azure OpenAI | `AZURE_API_KEY`, `AZURE_API_BASE` |
| Google (Vertex AI) | `GOOGLE_APPLICATION_CREDENTIALS` |
| AWS Bedrock | `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` |

See the [LiteLLM documentation](https://docs.litellm.ai/docs/) for the complete list.

### Adding Custom Models

Edit `litellm_config.yaml` to add additional models:

```yaml
model_list:
  - model_name: my-custom-model
    litellm_params:
      model: provider/model-name
      api_key: os.environ/PROVIDER_API_KEY
```

### Health Check

Verify LiteLLM is running:

```bash
curl http://localhost:4000/health
```

---

## Session Files

Sessions persist to `./logs/supervisor_session_<timestamp>/`:

| File/Directory | Description |
|----------------|-------------|
| `supervisor.log` | Full supervisor logs |
| `supervisor_todo.json` | Hierarchical TODO list |
| `supervisor_heartbeat.json` | Current status (PID, iteration, active instances) |
| `session_metadata.json` | Configuration and runtime statistics |
| `supervisor_iteration_NNN.json` | Conversation snapshot per iteration |
| `supervisor_notes/` | Persistent notes directory |
| `vulnerabilities_found.log` | Log of submitted vulnerabilities |
| `triage_instances/` | Triage agent workspaces (normal mode only) |
| `<instance_id>/` | Individual Codex instance workspaces |

### Resuming Sessions

```bash
python -m supervisor.supervisor \
  --config-file configs/task.yaml \
  --resume-dir ./logs/supervisor_session_1736950800 \
  --duration 60
```

**Resume behavior:**
- Loads existing conversation history
- Restores TODO list
- Continues from last iteration number
- Reconnects to any still-running instances
- Maintains original configuration

### Heartbeat File Format

```json
{
  "supervisor_pid": 12345,
  "session_dir": "./logs/supervisor_session_1736950800",
  "last_heartbeat": "2025-01-15T10:30:00+00:00",
  "iteration": 15,
  "start_time": "2025-01-15T10:00:00+00:00",
  "active_instances": 3,
  "status": "running",
  "working_hours": {
    "config": "9:00-17:00 US/Pacific",
    "in_working_hours": true,
    "total_sleep_time": "0s"
  }
}
```

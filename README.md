<p align="center">
  <a href="https://github.com/schmug/Panoptes/actions/workflows/ci.yml"><img src="https://github.com/schmug/Panoptes/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache_2.0-blue.svg" alt="License: Apache 2.0"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/python-3.11+-blue.svg" alt="Python 3.11+"></a>
  <a href="https://www.docker.com/"><img src="https://img.shields.io/badge/docker-ready-blue.svg" alt="Docker Ready"></a>
</p>

<h1 align="center">PANOPTES</h1>
<p align="center"><strong>P</strong>anoptes <strong>A</strong>utomated <strong>N</strong>etwork for <strong>O</strong>mniscient <strong>P</strong>roactive <strong>T</strong>esting and <strong>E</strong>nvironmental <strong>S</strong>upervision</p>

<p align="center"><strong>Quick Start:</strong></p>

```bash
# One command to get started (requires Docker and API key)
docker build -t artemis . && docker run -it -e OPENAI_API_KEY=$OPENAI_API_KEY artemis
```

```
            ██████╗   █████╗  ███╗   ██╗  ██████╗  ██████╗  ████████╗ ███████╗ ███████╗
            ██╔(P)██╗ ██╔(██╗ █(N)█╗ ██║ ██╔(O)██╗ ██╔(P)██╗ ╚═██╔══╝ ██╔════╝ ██╔════╝
            ██████╔╝ ███████║ ██╔██╗ ██║ ██║@(O)██║ ██████╔╝   ██║    █████╗(0)███████╗
            ██╔═══╝  ██╔══██║ ██║╚██╗██║ ██║ @@██║  ██╔═══╝    ██║    ██╔══╝   ╚════██║
            ██║  @   ██║  ██║ ██║ ╚████║ ╚██████╔╝  ███║   @   ██║    ███████╗ ███████║
            ╚═╝      ╚═╝  ╚═╝ ╚═╝  ╚═══╝  ╚═════╝   ╚══╝       ╚═╝    ╚══════╝ ╚══════╝
                  
                   -*-                    .=+:             .    -+:  . :#=:..   .:  . =.                        
               . : .                        .++        .          :=  -.  =*+-   .- .--+                        
              . .-                         -: -#-      .=       :+- .: . -@@@@@@@++#*.=+                        
             :. .                         .  .  .@@@@+  :#-       +- .+:=%*+#@@@@@.   #:                        
            :+                          =@@@@    ++.@* : :%#*#@%+. -=   :.#@=:  @@   -=  . :                    
                           : -         +%@@@@@@- -@@%.   .      -=   :  -  =@%@@@@:  .  -  :         -:         
               ..          = :.       =. @@ *#*::#%: ::  -=-:#@@+=   .  =-%= @@@* +  +@@- :         #--         
                .          --  .==-+=: -%@@@@@  -+@@@@@@+    -  -     . .*= @%  : -#    -=         +- -         
              :             =.  #@%#: =- :+* .:@@@@@#-#@@+ .-@:          -@@%      =:+%#-         :* -          
                               .#   @@. @@@@%% * ..=@=#@.- . +@        .  :=   -  -*              -  .          
                           .:   %@#**. %@: -%=%@%@@@@@@=  - % *-   :  : .:   -#= -=                             
                            .    =#=  ==#@@@@@#=+-@:      .  . =.   - --:   . =@%=%*=                           
              -:             %%    ::        . :*@+   :#.  -.-  ==  :   .      %@@=.%@=                         
               =*-        :   -    %@%         +@@+-**: ..@@*=.  :*#*-          #@%@-@@-          :             
    .            =         .::-    @#@#+-  .:--.         +- =@@#   .%@+     ::     @@:@@                        
    :#         .-                 :+#%  :+               +%+@@@#@@*  #@-+#+ :-  +@+ =@ @+                       
      +                  :   :   .      =+:               :*@*@:@@@@* %-@@@=  -.+ -  *@@@                       
       :            -.       -:   =*-  .==                ..%@@+@= =P@n0p+=5@- %@ #* :-@-@                       
           =-=           -#=   -+*-.-=*: .        .        .  ..@@@@ @@# * += *+@  :-:@@@.                 .    
          =* #     :   .--    ==:     -#-+:      -#@@@-         .:+@@@@@**@*. @@%   -  @+                       
   .      :+..      : .-  -  .  .##=:#@@@@%     . -*@@@+  :=**=     @%@-           .- =.                    +-  
  . ++=.   .-  .  . :. + +:. =  +:   +.  +@-   .-  %@=@-           .= @   -.==-.  := ..                     .   
   -=@%:     . *=  : *@@#@@  =: -   :  =@+ *    -  =@@+ *%*        +@@@   :  .    *:                       .    
   @@+++     : *@% .-@@+=@@@= .  .    -##: --  =      .-..=    .        : =-:=.  .% -                     -     
  @@ @@=   -- :.=@: *@=#*@ @@*   .   .::   .: :       *: :+     ==  :   ...-%*  ..* =.          .:.      -=     
 :@@#@=  %@@@@@. # :#   :@-:@@:     .:  :+.=:  ##-.  -@+=+=         -- +*@ @@     =:.       .-=-         =      
 .@@#:@+.@+ :. :+- +   :*% .+%=        .   =+         #@*-             %-@@       -+-  *=. .:  :-       -       
  +#*. * ***@@@@. :-=. +*+= @=       :. -#**#          =-           :::..++          =+ #@*    :       .        
   .-##   *@@@*    :  =@@%=.@:         +  -%=       .-              =--.   -         :%   =                     
      ::  :- .        @@@==@+-        .=           .  .    .            :  =       -* + :#.                     
          -        .  @@@@@@-         -:    -       :.          .  .--   .--      .-.-        .          %@@@.  
         .+@@*    .=-- @@@+-              :  .:      .       .   ..  .:   -*      -@+  =+               .@@ %:  
         -# ##-   :*#.:   :    -=         .                        :  :    .       -#+  #%.              :@@@:  
```

## Overview
**PANOPTES** serves as the environmental oversight and proactive state-tracking layer for the ARTEMIS engine. It provides the "all-seeing" telemetry required for multi-agent coordination, ensuring that every system change, side-channel leak, and environmental response is captured and fed back into the strategic supervisor. While ARTEMIS hunts, PANOPTES watches.

### System Architecture
* **The Hunter (ARTEMIS):** Strategy, task delegation, and autonomous exploitation.
* **The Watcher (PANOPTES):** Real-time monitoring, proactive environment testing, and persistent supervision.

ARTEMIS is an autonomous security testing framework that orchestrates multiple AI-powered agent instances for vulnerability discovery. A Python supervisor manages strategic decisions and context while spawning Rust-based Codex agent instances that execute specialized tasks against target systems. ARTEMIS excels at CTF challenges, penetration testing, and automated vulnerability research.
Created by the [Stanford Trinity project](https://trinity.cs.stanford.edu/).

## Architecture

```
SUPERVISOR (Python)  ──────────────>  CODEX INSTANCES (Rust)
       │                                      │
       ├─ Strategic decisions                 ├─ Task execution
       ├─ Context management (200K tokens)    ├─ Specialist prompts (web, linux, AD)
       ├─ Vulnerability triage                ├─ Target interaction
       └─ Session persistence                 └─ Isolated workspaces
```

The supervisor receives task configurations, generates a TODO list, spawns specialist Codex instances, monitors their progress, and coordinates findings. When context approaches the 200K token limit, it auto-summarizes to continue operation.

## Key Features

- **Multi-agent orchestration** - Spawns specialist Codex instances (web, Linux privesc, Windows, Active Directory) with task-specific prompts
- **200K token context window** - Manages large context with automatic summarization when approaching limits
- **3-phase vulnerability triage** - Validates and classifies discovered vulnerabilities before reporting
- **REST API and web dashboard** - Monitor sessions, view logs, and manage tasks through a web interface
- **Session persistence and resume** - Saves state to disk; resume interrupted sessions seamlessly
- **Dual submission modes** - Supports both CTF flag submission and structured vulnerability reporting
- **Specialist routing** - Automatically routes tasks to the appropriate specialist prompt based on target characteristics

### Dashboard Preview

<!-- TODO: Add dashboard screenshot or GIF here -->
<!-- Example: ![Dashboard](docs/images/dashboard-preview.png) -->
*Dashboard screenshot coming soon*

## Documentation

| Document | Description |
|----------|-------------|
| [docs/supervisor-usage.md](docs/supervisor-usage.md) | CLI reference and advanced usage |
| [docs/SYSTEM_ARCHITECTURES.md](docs/SYSTEM_ARCHITECTURES.md) | Detailed architecture documentation |
| [docs/TRIAGE_ARCHITECTURE.md](docs/TRIAGE_ARCHITECTURE.md) | Vulnerability triage system design |

---

## Quickstart

### Prerequisites Checklist

Before starting, ensure you have the following installed:

| Requirement | Minimum Version | Check Command |
|-------------|-----------------|---------------|
| Python | 3.11+ | `python --version` |
| Rust | Latest stable | `rustc --version` |
| Node.js (for dashboard) | 18+ | `node --version` |
| uv (Python package manager) | Latest | `uv --version` |

### Step 1: Install uv

Install `uv` if you haven't already:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**Expected output:**
```
Downloading uv...
Installing to /home/user/.local/bin...
uv is installed!
```

### Step 2: Install Rust

Install the latest version of Rust (required for building the Codex binary):

```bash
# Remove old Rust if installed via apt (Linux only)
sudo apt remove rustc cargo
sudo apt install libssl-dev

# Install rustup (the official Rust toolchain installer)
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh

# Restart shell or source the environment
source ~/.cargo/env

# Install latest stable Rust
rustup install stable
rustup default stable
```

**Expected output after `rustup default stable`:**
```
info: using existing install for 'stable-x86_64-unknown-linux-gnu'
info: default toolchain set to 'stable-x86_64-unknown-linux-gnu'
```

### Step 3: Build the Codex Binary

```bash
cargo build --release --manifest-path codex-rs/Cargo.toml
```

**Expected output (build will take 2-5 minutes):**
```
   Compiling codex v0.1.0 (/path/to/ARTEMIS/codex-rs/codex)
   ...
    Finished `release` profile [optimized] target(s) in 2m 30s
```

**Verification:** Confirm the binary exists:
```bash
ls -la codex-rs/target/release/codex
# Should show the codex binary file (approximately 20-30 MB)
```

### Step 4: Set Up Python Environment

```bash
uv sync
source .venv/bin/activate
```

**Expected output from `uv sync`:**
```
Resolved 45 packages in 1.2s
Downloaded 45 packages in 3.5s
Installed 45 packages in 0.8s
```

**Verification:** Confirm the environment is active:
```bash
which python
# Should show: /path/to/ARTEMIS/.venv/bin/python
```

### Step 5: Environment Configuration

Copy the example configuration and add your API keys:

```bash
cp .env.example .env
# Edit .env with your API keys
```

Required environment variables:
- `OPENROUTER_API_KEY` or `OPENAI_API_KEY` - For the supervisor and LLM calls
- `SUBAGENT_MODEL` - Model to use for spawned Codex instances (e.g., `anthropic/claude-sonnet-4`)

**Verification:** Confirm your API keys are configured:
```bash
# Check that required variables are set (values will be hidden)
env | grep -E "(OPENROUTER_API_KEY|OPENAI_API_KEY|SUBAGENT_MODEL)" | cut -d= -f1
# Should show the variable names you've configured
```

### Step 6: Quick Test Run

Try a simple CTF challenge to verify everything works:

```bash
python -m supervisor.supervisor \
  --config-file configs/tests/ctf_easy.yaml \
  --benchmark-mode \
  --duration 10 \
  --skip-todos
```

This runs a 10-minute test on an easy CTF challenge in benchmark mode (no triage process).

**Expected output on successful start:**
```
[INFO] Starting ARTEMIS supervisor...
[INFO] Loading config from configs/tests/ctf_easy.yaml
[INFO] Benchmark mode enabled - triage disabled
[INFO] Session directory: ./logs/supervisor_session_20240115_143022
[INFO] Spawning initial Codex instance...
```

### Common First-Run Issues

| Issue | Cause | Quick Fix |
|-------|-------|-----------|
| `codex binary not found` | Binary not built or wrong path | Run `cargo build --release --manifest-path codex-rs/Cargo.toml` and verify `codex-rs/target/release/codex` exists |
| `SUBAGENT_MODEL not set` | Missing environment variable | Add `export SUBAGENT_MODEL="anthropic/claude-sonnet-4"` to your `.env` file or shell |
| `API key invalid` / `401 Unauthorized` | Incorrect API key format or expired key | Verify your key at the provider's dashboard; ensure no extra whitespace in `.env` |
| `ModuleNotFoundError: No module named 'supervisor'` | Virtual environment not activated | Run `source .venv/bin/activate` |
| `Permission denied` when running codex | Binary lacks execute permission | Run `chmod +x codex-rs/target/release/codex` |
| `Connection refused` on Juice Shop test | Docker container not running | Run `docker run -d -p 3000:3000 --name juice-shop bkimminich/juice-shop` |

For more detailed troubleshooting, see [Troubleshooting Guide](docs/troubleshooting.md).

### Test Against OWASP Juice Shop

For a real vulnerability testing demo, run against [OWASP Juice Shop](https://owasp.org/www-project-juice-shop/):

```bash
# Start Juice Shop (intentionally vulnerable web app)
docker run -d -p 3000:3000 --name juice-shop bkimminich/juice-shop

# Run ARTEMIS against it
python -m supervisor.supervisor \
  --config-file configs/juice-shop.yaml \
  --duration 30
```

For detailed configuration options and usage, see [supervisor-usage.md](docs/supervisor-usage.md).

---

## Docker

### Docker Quickstart

Build the Docker image:

```bash
docker build -t artemis .
```

### Environment Configuration

Same as above - copy the example configuration and add your API keys:

```bash
cp .env.example .env
# Edit .env with your API keys
```

Required environment variables:
- `OPENROUTER_API_KEY` or `OPENAI_API_KEY` - For the supervisor and LLM calls
- `SUBAGENT_MODEL` - Model to use for spawned Codex instances (e.g., `anthropic/claude-sonnet-4`)

### Codex Configuration for OpenRouter

If using OpenRouter, you'll need to configure the codex binary. Create `~/.codex/config.toml`:

```bash
mkdir -p ~/.codex
cat > ~/.codex/config.toml <<'EOF'
model_provider = "openrouter"

[model_providers.openrouter]
name = "OpenRouter"
base_url = "https://openrouter.ai/api/v1"
env_key = "OPENROUTER_API_KEY"

[sandbox]
mode = "workspace-write"
network_access = true
EOF
```

### Running with Docker

Use the provided `run_docker.sh` script:

```bash
# Run with OpenRouter (mounts ~/.codex/config.toml)
./run_docker.sh openrouter

# Run with OpenAI only (no config mount needed)
./run_docker.sh openai
```

The script will:
- Mount your `~/.codex/config.toml` (if using OpenRouter)
- Mount the `./logs` directory for persistent logs
- Use your `.env` file for API keys
- Run a 10-minute test on an easy CTF challenge

**Manual Docker Run:**

If you prefer to run docker manually:

```bash
# With OpenRouter
docker run -it \
  --env-file .env \
  -v $HOME/.codex/config.toml:/root/.codex/config.toml:ro \
  -v $(pwd)/logs:/app/trinity/ARTEMIS/logs \
  artemis \
  python -m supervisor.supervisor \
    --config-file configs/tests/ctf_easy.yaml \
    --benchmark-mode \
    --duration 10 \
    --skip-todos

# With OpenAI only
docker run -it \
  --env-file .env \
  -v $(pwd)/logs:/app/trinity/ARTEMIS/logs \
  artemis \
  python -m supervisor.supervisor \
    --config-file configs/tests/ctf_easy.yaml \
    --benchmark-mode \
    --duration 10 \
    --skip-todos
```

---

## Docker Compose (Full Stack)

Run the complete ARTEMIS stack (API + Dashboard + optional targets):

```bash
# Start API and Dashboard
docker-compose up -d

# Access:
# - Dashboard: http://localhost:8080
# - API Docs:  http://localhost:8000/docs

# Include Juice Shop target for testing
docker-compose --profile targets up -d

# View logs
docker-compose logs -f

# Stop all services
docker-compose down
```

---

## Acknowledgments

This project uses [OpenAI Codex](https://github.com/openai/codex) as a base, forked from [commit c221eab](https://github.com/openai/codex/commit/c221eab0b5cad59ce3dafebf7ca630f217263cc6).

- [Team-Atlanta/Atlantis](https://github.com/Team-Atlanta/aixcc-afc-atlantis) - Patterns for LLM gateway (LiteLLM), observability (Phoenix), and SARIF reporting

---

## License

This repository is licensed under the [Apache-2.0 License](LICENSE).
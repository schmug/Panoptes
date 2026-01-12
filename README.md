<p align="center">
  <a href="https://github.com/schmug/Panoptes/actions/workflows/ci.yml"><img src="https://github.com/schmug/Panoptes/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache_2.0-blue.svg" alt="License: Apache 2.0"></a>
  <a href="https://www.docker.com/"><img src="https://img.shields.io/badge/docker-ready-blue.svg" alt="Docker Ready"></a>
</p>

<h1 align="center">PANOPTES</h1>
<p align="center">Autonomous Security Testing Dashboard</p>

<p align="center">
  <strong>Web-based interface for orchestrating AI-powered vulnerability discovery</strong>
</p>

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
```

---

## Quick Start

```bash
# Clone and start
git clone https://github.com/schmug/Panoptes.git
cd Panoptes

# Configure API keys
cp .env.example .env
# Edit .env with your OPENROUTER_API_KEY and SUBAGENT_MODEL

# Launch the stack
docker compose up -d

# Access the dashboard
open http://localhost:8080
```

**That's it.** The dashboard is now running at [localhost:8080](http://localhost:8080).

---

## What is Panoptes?

Panoptes is a web dashboard for autonomous security testing. It orchestrates multiple AI agents to discover vulnerabilities in target systems, providing real-time monitoring, session management, and structured reporting.

**Key capabilities:**
- **Session Management** - Create, monitor, pause, and resume security testing sessions
- **Real-time Logs** - View agent activity with severity filtering
- **Multi-agent Orchestration** - Spawns specialist agents for different attack vectors
- **Vulnerability Triage** - 3-phase validation before reporting findings
- **Report Generation** - Export findings as CSV, PDF, or SARIF
- **Security Tool Integrations** - Metasploit Framework, Nuclei scanner, and more

Built on [ARTEMIS](https://github.com/Stanford-Trinity/ARTEMIS) from Stanford Trinity.

---

## Configuration

### Required Environment Variables

Create a `.env` file with:

```bash
# LLM API access (one required)
OPENROUTER_API_KEY=your_key_here
# or
OPENAI_API_KEY=your_key_here

# Model for spawned agents
SUBAGENT_MODEL=anthropic/claude-sonnet-4
```

### Optional Configuration

```bash
# Override supervisor model
SUPERVISOR_MODEL=openai/gpt-4o

# LLM debug logging
LLM_LOG_LEVEL=1
```

### Codex Configuration (OpenRouter users)

If using OpenRouter, create `~/.codex/config.toml`:

```toml
model_provider = "openrouter"

[model_providers.openrouter]
name = "OpenRouter"
base_url = "https://openrouter.ai/api/v1"
env_key = "OPENROUTER_API_KEY"
```

### Security Tool Integrations (Optional)

Panoptes can integrate with external security tools for enhanced capabilities:

#### Metasploit Framework

To enable Metasploit integration for exploit execution and session management:

```bash
# Add to .env
MSF_RPC_PASSWORD=your_secure_password

# Start msfrpcd
msfrpcd -U msf -P your_secure_password -p 55553 -a 127.0.0.1 -f
```

See [docs/metasploit-integration.md](docs/metasploit-integration.md) for detailed setup and usage.

---

## Usage

### Starting a Session

1. Open the dashboard at [localhost:8080](http://localhost:8080)
2. Click **New Session**
3. Select a config file (e.g., `configs/juice-shop.yaml`)
4. Set duration and options
5. Click **Start**

### Testing with Juice Shop

```bash
# Start the full stack with Juice Shop target
docker compose --profile targets up -d

# Dashboard: http://localhost:8080
# Juice Shop: http://localhost:3000
```

### Viewing Logs

- **Session logs** - Click a session to view real-time agent activity
- **Log filtering** - Filter by severity (DEBUG, INFO, WARNING, ERROR)
- **Search** - Full-text search across log entries

---

## Services

| Service | Port | Description |
|---------|------|-------------|
| Dashboard | 8080 | Web interface |
| API | 8000 | REST API ([docs](http://localhost:8000/docs)) |
| Phoenix | 6006 | LLM observability |
| Juice Shop | 3000 | Test target (with `--profile targets`) |

---

## Documentation

| Document | Description |
|----------|-------------|
| [docs/supervisor-usage.md](docs/supervisor-usage.md) | CLI reference and advanced usage |
| [docs/api-reference.md](docs/api-reference.md) | REST API documentation |
| [docs/configuration.md](docs/configuration.md) | Configuration options |
| [docs/metasploit-integration.md](docs/metasploit-integration.md) | Metasploit Framework integration guide |

---

## Development

```bash
# Run locally (without Docker)
uv sync
source .venv/bin/activate
uvicorn supervisor.api.main:app --reload

# Dashboard development
cd dashboard
npm install
npm run dev
```

---

## Acknowledgments

- [Stanford Trinity / ARTEMIS](https://github.com/Stanford-Trinity/ARTEMIS) - Core agent engine and original research
- [Team-Atlanta/Atlantis](https://github.com/Team-Atlanta/aixcc-afc-atlantis) - LiteLLM, Phoenix, and SARIF patterns

---

## License

[Apache-2.0](LICENSE)

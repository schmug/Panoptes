# Technology Stack

## Backend (Supervisor)
*   **Language:** Python 3.11+
*   **Framework:** FastAPI (for REST API)
*   **Package Manager:** `uv`
*   **Key Libraries:** `openai`, `aiofiles`, `pyyaml`, `psutil`, `tiktoken`

## Sub-Agents (Codex)
*   **Language:** Rust
*   **Build System:** `cargo`
*   **Architecture:** Modular Rust crates (cli, core, exec, etc.)
*   **Communication:** JSON-based protocol over stdio/IPC

## Frontend (Dashboard)
*   **Framework:** React (inferred)
*   **Build Tool:** Vite
*   **Runtime:** Node.js (18+)
*   **Package Manager:** `npm`

## Infrastructure & Tooling
*   **Containerization:** Docker, Docker Compose
*   **Version Control:** Git
*   **Testing:** `pytest` (Python), `cargo test` (Rust)
*   **Linting/Formatting:** `ruff` (Python), `rustfmt` (Rust), `eslint` (Dashboard)

## 2026-01-01 - Command Injection in Supervisor API
**Vulnerability:** The `POST /sessions` endpoint allowed users to specify the `codex_binary` path. This value was passed directly to `subprocess.Popen` (or similar), allowing command injection if the user pointed it to a malicious executable or a system binary like `touch` or `bash`.
**Learning:** Never expose executable paths or command arguments to user input, even in internal APIs if they can be accessed by untrusted users or if defense-in-depth is desired. Pydantic models with default values from environment variables can inadvertently expose these settings to API users if included in the request model.
**Prevention:** Remove sensitive configuration options from API request models. Use server-side configuration (environment variables or config files) for paths and binaries.

## 2026-01-02 - Remote Code Execution via Nuclei Binary Path
**Vulnerability:** The `run_nuclei_scan` tool in `SupervisorTools` accepted a `nuclei` configuration dictionary from the user's session config. This included a `binary` field that was passed to `subprocess`, allowing arbitrary command execution if a malicious binary path was provided.
**Learning:** Even if one entry point is fixed (`codex_binary`), similar patterns often exist elsewhere (`nuclei_binary`). Configuration dictionaries passed through multiple layers can hide dangerous overrides.
**Prevention:** Explicitly ignore or overwrite dangerous configuration fields (like binary paths) at the usage site. Rely strictly on environment variables or secure defaults for executable paths.

## 2026-01-16 - Path Traversal in Session Deletion
**Vulnerability:** The `DELETE /sessions/{session_id}` endpoint (and others) constructed file paths using `Path("./logs") / f"supervisor_{session_id}"` without validating `session_id`. While FastAPI's default routing prevents slashes in path parameters, relying on this implicit behavior is fragile. If the routing logic changed (e.g., using `:path`), users could delete arbitrary directories via `shutil.rmtree`.
**Learning:** Manual path construction with user input is error-prone. Implicit framework protections (like routing) should not be the primary security control for file system operations.
**Prevention:** Centralize path resolution logic (like `_get_session_dir`) that includes strict validation, and force all endpoints to use it.

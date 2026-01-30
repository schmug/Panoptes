## 2026-01-01 - Command Injection in Supervisor API
**Vulnerability:** The `POST /sessions` endpoint allowed users to specify the `codex_binary` path. This value was passed directly to `subprocess.Popen` (or similar), allowing command injection if the user pointed it to a malicious executable or a system binary like `touch` or `bash`.
**Learning:** Never expose executable paths or command arguments to user input, even in internal APIs if they can be accessed by untrusted users or if defense-in-depth is desired. Pydantic models with default values from environment variables can inadvertently expose these settings to API users if included in the request model.
**Prevention:** Remove sensitive configuration options from API request models. Use server-side configuration (environment variables or config files) for paths and binaries.

## 2026-01-02 - Remote Code Execution via Nuclei Binary Path
**Vulnerability:** The `run_nuclei_scan` tool in `SupervisorTools` accepted a `nuclei` configuration dictionary from the user's session config. This included a `binary` field that was passed to `subprocess`, allowing arbitrary command execution if a malicious binary path was provided.
**Learning:** Even if one entry point is fixed (`codex_binary`), similar patterns often exist elsewhere (`nuclei_binary`). Configuration dictionaries passed through multiple layers can hide dangerous overrides.
**Prevention:** Explicitly ignore or overwrite dangerous configuration fields (like binary paths) at the usage site. Rely strictly on environment variables or secure defaults for executable paths.

## 2026-01-03 - Path Traversal in Session IDs
**Vulnerability:** The `session_id` parameter in API endpoints was used directly to construct file paths (e.g., `Path("./logs") / f"supervisor_{session_id}"`). This allowed potential path traversal if the ID contained `..` or `/`, although FastAPI's routing structure mitigated simple exploits. A more critical vulnerability existed in `start_session` where `resume_id` could be an arbitrary path, allowing arbitrary file creation/overwriting.
**Learning:** Framework-level routing (FastAPI) provides some implicit protection against path traversal in path parameters, but it shouldn't be relied upon as the sole defense. Explicit validation of identifiers is crucial, especially when they map to filesystem resources. Also, features like "resume from directory" can inadvertently introduce arbitrary file write vulnerabilities if exposed via API without strict validation.
**Prevention:** Implemented strict `validate_identifier` (alphanumeric + `-_` only) for all ID parameters (`session_id`, `instance_id`, `resume_id`). This sanitizes inputs before they reach any logic or filesystem operations.

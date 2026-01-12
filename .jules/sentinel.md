## 2026-01-01 - Command Injection in Supervisor API
**Vulnerability:** The `POST /sessions` endpoint allowed users to specify the `codex_binary` path. This value was passed directly to `subprocess.Popen` (or similar), allowing command injection if the user pointed it to a malicious executable or a system binary like `touch` or `bash`.
**Learning:** Never expose executable paths or command arguments to user input, even in internal APIs if they can be accessed by untrusted users or if defense-in-depth is desired. Pydantic models with default values from environment variables can inadvertently expose these settings to API users if included in the request model.
**Prevention:** Remove sensitive configuration options from API request models. Use server-side configuration (environment variables or config files) for paths and binaries.

## 2026-06-25 - Denial of Service via Log File Memory Exhaustion
**Vulnerability:** The `get_session_logs` and `get_instance_logs` endpoints used `f.readlines()` to read log files. This loads the entire file into memory before slicing the last `N` lines. For large log files (common in long-running sessions), this causes memory spikes and potential service crashes (DoS).
**Learning:** Standard file reading methods like `readlines()` are dangerous for potentially large files in production services. Always use streaming or chunk-based reading when only a portion of the file is needed.
**Prevention:** Implemented `read_last_lines_sync` helper that reads files backwards in chunks, ensuring only the requested data is loaded into memory.

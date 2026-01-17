## 2026-01-01 - Command Injection in Supervisor API
**Vulnerability:** The `POST /sessions` endpoint allowed users to specify the `codex_binary` path. This value was passed directly to `subprocess.Popen` (or similar), allowing command injection if the user pointed it to a malicious executable or a system binary like `touch` or `bash`.
**Learning:** Never expose executable paths or command arguments to user input, even in internal APIs if they can be accessed by untrusted users or if defense-in-depth is desired. Pydantic models with default values from environment variables can inadvertently expose these settings to API users if included in the request model.
**Prevention:** Remove sensitive configuration options from API request models. Use server-side configuration (environment variables or config files) for paths and binaries.

## 2026-01-02 - Remote Code Execution via Nuclei Binary Path
**Vulnerability:** The `run_nuclei_scan` tool in `SupervisorTools` accepted a `nuclei` configuration dictionary from the user's session config. This included a `binary` field that was passed to `subprocess`, allowing arbitrary command execution if a malicious binary path was provided.
**Learning:** Even if one entry point is fixed (`codex_binary`), similar patterns often exist elsewhere (`nuclei_binary`). Configuration dictionaries passed through multiple layers can hide dangerous overrides.
**Prevention:** Explicitly ignore or overwrite dangerous configuration fields (like binary paths) at the usage site. Rely strictly on environment variables or secure defaults for executable paths.

## 2026-01-03 - DoS via Memory Exhaustion in Log Reading
**Vulnerability:** The API endpoint `GET /sessions/{id}/logs` and similar instance log endpoints used `f.readlines()` to read log files. This reads the entire file into memory before slicing the tail, enabling a Denial of Service (DoS) attack if log files become very large (e.g., gigabytes).
**Learning:** `readlines()` or `read()` on potentially unbounded files is a common scalability and availability risk. Even with a limit on returned lines (`tail`), the reading operation can still consume O(N) memory.
**Prevention:** Use efficient backward-seeking file reading (e.g., seeking to end and reading chunks backwards) to extract only the required data without loading the full file. Use asynchronous file I/O (`aiofiles`) to prevent blocking the event loop.

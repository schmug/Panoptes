## 2026-01-01 - Command Injection in Supervisor API
**Vulnerability:** The `POST /sessions` endpoint allowed users to specify the `codex_binary` path. This value was passed directly to `subprocess.Popen` (or similar), allowing command injection if the user pointed it to a malicious executable or a system binary like `touch` or `bash`.
**Learning:** Never expose executable paths or command arguments to user input, even in internal APIs if they can be accessed by untrusted users or if defense-in-depth is desired. Pydantic models with default values from environment variables can inadvertently expose these settings to API users if included in the request model.
**Prevention:** Remove sensitive configuration options from API request models. Use server-side configuration (environment variables or config files) for paths and binaries.

## 2026-01-11 - Nuclei Command Injection via Config
**Vulnerability:** The `nuclei.binary` path in the session configuration was used directly in `supervisor/tools.py` and `supervisor/nuclei_prescan.py` to execute the Nuclei scanner. A user with control over the session configuration could specify a malicious binary path, leading to arbitrary command execution (RCE).
**Learning:** Even if one instance of a vulnerability is fixed (like `codex_binary`), similar patterns might exist elsewhere. Always audit all usages of `subprocess` or `asyncio.create_subprocess_exec` to ensure no arguments are derived from untrusted input without strict validation or whitelisting.
**Prevention:** Removed the ability to specify `nuclei_binary` from the configuration dictionary. It is now strictly controlled via the `NUCLEI_BINARY` environment variable.

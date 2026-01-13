## 2026-01-01 - Command Injection in Supervisor API
**Vulnerability:** The `POST /sessions` endpoint allowed users to specify the `codex_binary` path. This value was passed directly to `subprocess.Popen` (or similar), allowing command injection if the user pointed it to a malicious executable or a system binary like `touch` or `bash`.
**Learning:** Never expose executable paths or command arguments to user input, even in internal APIs if they can be accessed by untrusted users or if defense-in-depth is desired. Pydantic models with default values from environment variables can inadvertently expose these settings to API users if included in the request model.
**Prevention:** Remove sensitive configuration options from API request models. Use server-side configuration (environment variables or config files) for paths and binaries.

## 2024-05-23 - Path Traversal in API IDs
**Vulnerability:** API endpoints accepted unvalidated 'session_id' and 'instance_id' parameters which were used to construct file paths.
**Learning:** Even if frameworks like FastAPI might block some encoded slashes by default, explicit validation is required to ensure defense in depth and consistent security regardless of server configuration.
**Prevention:** Added '_validate_id' helper function that rejects '..', '/', and '\' in IDs, applied to all relevant endpoints.

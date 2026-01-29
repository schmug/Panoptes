## 2026-01-01 - Command Injection in Supervisor API
**Vulnerability:** The `POST /sessions` endpoint allowed users to specify the `codex_binary` path. This value was passed directly to `subprocess.Popen` (or similar), allowing command injection if the user pointed it to a malicious executable or a system binary like `touch` or `bash`.
**Learning:** Never expose executable paths or command arguments to user input, even in internal APIs if they can be accessed by untrusted users or if defense-in-depth is desired. Pydantic models with default values from environment variables can inadvertently expose these settings to API users if included in the request model.
**Prevention:** Remove sensitive configuration options from API request models. Use server-side configuration (environment variables or config files) for paths and binaries.

## 2026-01-02 - Remote Code Execution via Nuclei Binary Path
**Vulnerability:** The `run_nuclei_scan` tool in `SupervisorTools` accepted a `nuclei` configuration dictionary from the user's session config. This included a `binary` field that was passed to `subprocess`, allowing arbitrary command execution if a malicious binary path was provided.
**Learning:** Even if one entry point is fixed (`codex_binary`), similar patterns often exist elsewhere (`nuclei_binary`). Configuration dictionaries passed through multiple layers can hide dangerous overrides.
**Prevention:** Explicitly ignore or overwrite dangerous configuration fields (like binary paths) at the usage site. Rely strictly on environment variables or secure defaults for executable paths.

## 2026-01-29 - Argument Injection in Instance Manager
**Vulnerability:** The `spawn_instance` method in `InstanceManager` appended `task_description` to the `codex` command arguments without separating it from flags. If the `task_description` started with `-`, it could be interpreted as a flag by the `codex` binary (e.g., `clap` parser), leading to argument injection.
**Learning:** Always use the `--` separator when passing untrusted input as positional arguments to a command line tool, especially if the tool uses a parser that might misinterpret them as flags.
**Prevention:** In `subprocess` calls, ensure positional arguments are clearly separated from options using `--` or by placing them in positions where they cannot be interpreted as flags (though `--` is safer).

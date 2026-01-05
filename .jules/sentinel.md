## 2025-01-04 - Command Injection in Nuclei Tool
**Vulnerability:** The `run_nuclei_scan` tool allowed the `nuclei_binary` path to be specified via the session configuration object, which is user-controlled via the `start_session` API. This allowed an attacker to execute arbitrary commands by setting `nuclei.binary` to something like `/bin/bash` or a malicious script.

**Learning:** When tools wrap external binaries, configuration for the binary path MUST come exclusively from trusted sources (environment variables or hardcoded constants), never from user input or session-specific configuration objects that the user can influence.

**Prevention:** I modified `supervisor/tools.py` to explicitly ignore the `binary` field from the session configuration when calling `run_nuclei_scan`. The `nuclei.py` module already defaults to `os.getenv("NUCLEI_BINARY")` if no binary is provided, which is the secure behavior. I also added a regression test `tests/unit/test_security_nuclei_rce.py` to ensure this path cannot be re-enabled.

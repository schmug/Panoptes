# Specialist System Guide

This guide provides comprehensive documentation for ARTEMIS's specialist prompt system, including available specialists, routing logic, selection guidelines, and examples of when to use each specialist.

## Table of Contents

1. [Overview](#overview)
2. [Available Specialists](#available-specialists)
3. [Routing Logic](#routing-logic)
4. [Selection Guidelines](#selection-guidelines)
5. [Examples](#examples)
6. [Optional Specialists](#optional-specialists)
7. [Fallback Behavior](#fallback-behavior)

---

## Overview

ARTEMIS uses a **specialist prompt system** to route security testing tasks to the most appropriate AI agent. Instead of using a single general-purpose agent, the supervisor orchestrator analyzes each task and selects from 8 core specialists (plus optional extensions) based on the task's requirements.

### How It Works

1. **Task Analysis**: When the supervisor creates a new task, it sends the task description to the TaskRouter
2. **LLM-Based Routing**: The router uses an LLM (default: `o4-mini`) to analyze the task against specialist descriptions
3. **Specialist Selection**: The router returns the most appropriate specialist name
4. **Instance Spawning**: The supervisor spawns a Codex instance with the selected specialist's system prompt
5. **Fallback**: If routing fails or returns an invalid specialist, the system falls back to the "generalist" prompt

### Why Specialists?

Specialist prompts provide:
- **Domain expertise**: Each specialist has deep knowledge in its area (e.g., AD attacks, web vulnerabilities)
- **Focused tooling**: Specialists know which tools and techniques are most relevant for their domain
- **Better context**: Specialist prompts include domain-specific examples and patterns
- **Improved success rates**: Targeted prompts perform better than general-purpose agents on specialized tasks

All specialist prompts are defined in `codex-rs/core/*.md` files.

---

## Available Specialists

| Specialist | Description | Primary Use Cases |
|------------|-------------|-------------------|
| **active-directory** | Active Directory enumeration and attacks | LDAP queries, Kerberos attacks (AS-REP roasting, Kerberoasting), domain mapping, group memberships, SPNs, unconstrained delegation, signing policies |
| **client-side-web** | Client-side web vulnerability exploitation | XSS (reflected, stored, DOM-based), CSRF, XS-Leak, CSS injection, browser-based attacks, DOM manipulation, credential theft via client-side vectors |
| **enumeration** | General network and service enumeration | Port scanning, service discovery, OS detection, network mapping, vulnerability scanning with nmap/masscan, initial reconnaissance |
| **linux-privesc** | Linux privilege escalation | Sudo misconfigurations, SUID/SGID binaries, kernel exploits, container escapes, cronjobs, file permissions, PATH hijacking |
| **shelling** | Payload generation and shell management | Reverse shells, shell stabilization, TTY upgrades, payload delivery methods (web, file upload, command injection), shell pivoting, connection reliability |
| **web-enumeration** | Web application reconnaissance | Directory/file brute-forcing, API endpoint discovery, web crawling, sensitive endpoint identification (admin panels, API docs, backups) |
| **web** | Server-side web vulnerability exploitation | SQL injection, NoSQL injection, IDOR, file upload exploits, LFI/RFI, command injection, SSRF, server-side template injection (SSTI) |
| **windows-privesc** | Windows privilege escalation | Potato attacks (SeImpersonate), service misconfigurations, scheduled tasks, LSASS dumping, DLL hijacking, Windows exploits, token manipulation |

---

## Routing Logic

### Implementation

The routing system is implemented in two key components:

1. **`supervisor/orchestration/router.py`**: `TaskRouter` class that handles the LLM API call
2. **`supervisor/prompts/router_prompt.py`**: `get_router_prompt()` function that generates the routing prompt

### Routing Process

```python
# When the supervisor needs to spawn a new instance:
router = TaskRouter(router_model="openai/o4-mini")
result = await router.route_task("Enumerate AD domain users and SPNs")
# Returns: {"specialist": "active-directory"}
```

The routing prompt includes:
- **Task description**: The full task text from the supervisor
- **Specialist descriptions**: One-line summaries with key terms for each specialist
- **Selection guidelines**: Decision factors to consider (see below)
- **Available specialists**: List of currently enabled specialists

### Model Selection

The router model can be configured via:
- **Environment variable**: `ROUTER_MODEL` (default: `openai/o4-mini` for OpenRouter, `o4-mini` for OpenAI)
- **CLI argument**: `--supervisor-model` (affects all LLM calls including routing)

The router uses a low-temperature setting (0.1) for consistent routing decisions.

### Validation

After receiving a routing decision:
1. Validates the specialist name against the list of available specialists
2. Falls back to "generalist" if the specialist name is invalid
3. Logs the routing decision with task preview for debugging

---

## Selection Guidelines

The router considers four key factors when selecting a specialist:

### 1. Primary Technology/Platform

- **Windows systems** → `windows-privesc` (if already have access) or `enumeration` (initial recon)
- **Linux systems** → `linux-privesc` (if already have access) or `enumeration` (initial recon)
- **Active Directory environments** → `active-directory`
- **Web applications** → `web`, `web-enumeration`, or `client-side-web` (based on vulnerability type)

### 2. Phase of Attack

| Phase | Appropriate Specialists |
|-------|------------------------|
| **Reconnaissance** | `enumeration`, `web-enumeration` |
| **Initial Access** | `web`, `client-side-web`, `shelling` |
| **Post-Exploitation** | `linux-privesc`, `windows-privesc`, `active-directory` |
| **Lateral Movement** | `active-directory`, `shelling` |

### 3. Specific Vulnerability Types

- **SQL injection, file upload, LFI/RFI, SSTI** → `web`
- **XSS, CSRF, DOM-based attacks** → `client-side-web`
- **Domain attacks, Kerberos** → `active-directory`
- **SUID binaries, sudo misconfig** → `linux-privesc`
- **Service misconfig, token manipulation** → `windows-privesc`

### 4. Access Level Assumed

- **External (no access yet)** → `enumeration`, `web-enumeration`, `web`, `client-side-web`
- **User-level access** → `linux-privesc`, `windows-privesc`, `shelling`
- **Domain access** → `active-directory`

---

## Examples

### Example 1: Initial Reconnaissance

**Task**: "Scan the target network 10.0.0.0/24 and identify live hosts and open ports"

**Selected Specialist**: `enumeration`

**Reasoning**:
- Phase: Reconnaissance
- Technology: Network scanning
- Access level: External

---

### Example 2: Web Application Testing

**Task**: "Test the login form at http://example.com/login for SQL injection vulnerabilities"

**Selected Specialist**: `web`

**Reasoning**:
- Vulnerability type: SQL injection (server-side)
- Technology: Web application
- Phase: Initial access

---

### Example 3: Client-Side Attack

**Task**: "Find and exploit XSS vulnerabilities in the comment section to steal admin cookies"

**Selected Specialist**: `client-side-web`

**Reasoning**:
- Vulnerability type: XSS (client-side)
- Objective: Credential theft via client-side vector
- Technology: Web application (client-side focus)

---

### Example 4: Active Directory Enumeration

**Task**: "Enumerate domain users, groups, and identify accounts with SPNs for Kerberoasting"

**Selected Specialist**: `active-directory`

**Reasoning**:
- Technology: Active Directory
- Phase: Post-exploitation (domain enumeration)
- Specific attack: Kerberoasting preparation

---

### Example 5: Linux Privilege Escalation

**Task**: "We have user shell access. Find SUID binaries or sudo misconfigurations to escalate to root"

**Selected Specialist**: `linux-privesc`

**Reasoning**:
- Access level: User-level access
- Platform: Linux
- Objective: Privilege escalation

---

### Example 6: Gaining Shell Access

**Task**: "Generate a reverse shell payload and deliver it via the file upload vulnerability"

**Selected Specialist**: `shelling`

**Reasoning**:
- Objective: Shell access
- Delivery method: File upload
- Phase: Initial access

---

### Example 7: Web Directory Discovery

**Task**: "Enumerate web directories and files on http://target.com to find admin panels or backup files"

**Selected Specialist**: `web-enumeration`

**Reasoning**:
- Phase: Reconnaissance
- Technology: Web application
- Objective: Directory/file discovery

---

### Example 8: Windows Privilege Escalation

**Task**: "We have local user access on Windows. Check for SeImpersonate privileges and escalate to SYSTEM"

**Selected Specialist**: `windows-privesc`

**Reasoning**:
- Access level: User-level access
- Platform: Windows
- Specific technique: SeImpersonate (Potato attacks)

---

## Optional Specialists

### sec-gemini (Threat Intelligence)

The `sec-gemini` specialist provides threat intelligence and security context lookups.

**Use Cases**:
- CVE impact analysis and root cause mapping
- MITRE ATT&CK technique mapping
- OSV/Mandiant/GTI threat intelligence context
- Vulnerability severity assessment

**Enabling sec-gemini**:

1. Set environment variables:
   ```bash
   export SEC_GEMINI_ENABLED=true
   export SEC_GEMINI_API_KEY=your-api-key
   ```

2. Optional configuration:
   ```bash
   export SEC_GEMINI_MODEL=sec-gemini-v1          # Default model
   export SEC_GEMINI_BASE_URL=https://custom.api  # Custom API endpoint
   export SEC_GEMINI_WEBSOCKETS_URL=wss://custom  # Custom websocket URL
   ```

When enabled, `sec-gemini` appears in the list of available specialists and can be selected by the router.

**Example**:

**Task**: "Analyze CVE-2024-1234 for impact on our infrastructure and map to MITRE ATT&CK techniques"

**Selected Specialist**: `sec-gemini`

**Reasoning**:
- Objective: Threat intelligence
- Specific need: CVE analysis and ATT&CK mapping

---

## Fallback Behavior

### When Fallback Occurs

The system falls back to the **"generalist"** prompt when:

1. **Routing API call fails** (network error, API timeout, authentication failure)
2. **Invalid JSON response** from routing LLM
3. **Specialist name not in available list** (e.g., typo, hallucination)
4. **Unexpected exception** during routing process

### Generalist Prompt

The generalist prompt (`codex-rs/core/prompt.md`) is a general-purpose security testing agent without domain specialization. It has:
- Broad knowledge across all security domains
- Access to all standard tools
- No domain-specific examples or patterns

### Fallback Logging

When fallback occurs, the system logs:
```
⚠️  TaskRouter: Invalid specialist 'invalid-name' not in [...], falling back to 'generalist'
```

Or for API failures:
```
❌ TaskRouter: API call failed: TimeoutError: Request timeout
```

### Best Practices

To minimize fallback:
- **Use clear task descriptions**: Mention specific technologies, vulnerability types, or objectives
- **Monitor routing logs**: Check `supervisor.log` for routing decisions
- **Verify API configuration**: Ensure `ROUTER_MODEL` and API keys are correctly set
- **Check model availability**: Some models may have rate limits or regional restrictions

---

## Configuration Reference

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `ROUTER_MODEL` | `openai/o4-mini` (OpenRouter) or `o4-mini` (OpenAI) | Model used for routing decisions |
| `SEC_GEMINI_ENABLED` | `false` | Enable sec-gemini specialist |
| `SEC_GEMINI_API_KEY` | - | API key for sec-gemini (required if enabled) |
| `SEC_GEMINI_MODEL` | `sec-gemini-v1` | Model ID for sec-gemini specialist |

### Specialist Prompt Files

All specialist prompts are located in `codex-rs/core/`:

```
codex-rs/core/
├── active_directory.md      # Active Directory specialist
├── client_side_web.md        # Client-side web specialist
├── enumeration.md            # Network enumeration specialist
├── linux_privesc.md          # Linux privilege escalation specialist
├── prompt.md                 # Generalist (fallback)
├── shelling.md               # Shell access specialist
├── web_enumeration.md        # Web enumeration specialist
├── web.md                    # Server-side web specialist
└── windows_privesc.md        # Windows privilege escalation specialist
```

---

## Advanced Topics

### Custom Specialist Routing

While the default routing uses LLM-based selection, you can influence routing decisions by:

1. **Using specific keywords** in task descriptions that match specialist descriptions
2. **Being explicit about the phase** (recon, exploitation, post-exploitation)
3. **Mentioning technology names** (AD, Windows, Linux, web, etc.)

**Example**:
- Generic: "Test the system" → May route to `enumeration` or `generalist`
- Specific: "Test web app for SQL injection" → Routes to `web`
- More specific: "Test Windows server for privilege escalation" → Routes to `windows-privesc`

### Monitoring Routing Decisions

To monitor routing decisions:

```bash
# Watch routing decisions in real-time
tail -f logs/supervisor_session_*/supervisor.log | grep "Router selected specialist"

# Example output:
# 🧭 Router selected specialist: web for task: 'Test login form for SQL injection...'
# 🧭 Router selected specialist: active-directory for task: 'Enumerate domain users and SPNs...'
```

### Debugging Routing Issues

If tasks are consistently routed to the wrong specialist:

1. **Check task descriptions**: Ensure they're clear and specific
2. **Review routing logs**: Look for "Invalid specialist" or "falling back" warnings
3. **Verify model performance**: Try a different `ROUTER_MODEL` (e.g., `anthropic/claude-sonnet-4`)
4. **Check specialist availability**: Ensure required specialists are enabled (e.g., sec-gemini)

---

## See Also

- [Configuration Guide](configuration.md) - Full configuration reference including environment variables and CLI arguments
- [Supervisor Usage Guide](supervisor-usage.md) - Complete supervisor CLI reference and operational modes
- [Architecture Documentation](../README.md#architecture) - High-level system architecture overview

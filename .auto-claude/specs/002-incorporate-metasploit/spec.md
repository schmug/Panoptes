# Specification: Incorporate Metasploit Integration

## Overview

This feature adds Metasploit Framework integration to Panoptes, enabling users to discover, configure, and execute exploits through both the CLI and Web UI. The integration will use the pymetasploit3 library to communicate with msfrpcd (Metasploit RPC daemon), allowing security testers to leverage Metasploit's extensive exploit database within their existing Panoptes workflows. This follows the established pattern used for Nuclei integration, providing a consistent interface across external security tools.

## Workflow Type

**Type**: feature

**Complexity**: standard

**Rationale**: This task adds new functionality (Metasploit integration) to an existing system without modifying core architecture. It requires creating new API endpoints, CLI commands, Web UI components, and backend service modules, following established patterns for tool integration. Complexity is standard due to the need for async wrappers, WebSocket implementation, and security controls, but the pattern is well-established (following Nuclei integration).

## Task Scope

### Services Involved
- **supervisor** (primary) - Python backend service that will host the Metasploit integration logic, API endpoints, and orchestration
- **dashboard** (integration) - React frontend that will provide UI components for browsing exploits and managing sessions
- **msfrpcd** (new dependency) - External Metasploit RPC daemon that must run as a prerequisite service

### This Task Will:
- [ ] Add pymetasploit3 integration module (`supervisor/metasploit.py`) for msfrpcd communication
- [ ] Create FastAPI endpoints for exploit browsing, execution, and session management
- [ ] Build React components for Metasploit operations in the dashboard
- [ ] Add dependency management (pymetasploit3, msgpack version constraints)
- [ ] Implement async wrappers for synchronous pymetasploit3 calls
- [ ] Add security controls (input validation, authentication, audit logging)
- [ ] Create CLI commands for Metasploit operations (not part of codex-rs, but Python CLI)
- [ ] Add WebSocket support for real-time session output streaming

### Out of Scope:
- Installing or managing Metasploit Framework itself (user responsibility)
- Custom exploit development or modification
- Advanced Metasploit features (e.g., pivoting, advanced post-exploitation modules)
- Integration with codex-rs binary (this is Python-only integration)

## Service Context

### supervisor (Python Backend)

**Tech Stack:**
- Language: Python 3.11+
- Framework: FastAPI
- Key directories: `supervisor/`, `supervisor/api/`
- Package manager: uv

**Entry Point:** `supervisor/supervisor.py` (main orchestrator), `supervisor/api/main.py` (API server)

**How to Run:**
```bash
# API server
uvicorn supervisor.api.main:app --host 0.0.0.0 --port 8000

# CLI (if commands added to supervisor.py)
python -m supervisor.supervisor --help
```

**Port:** 8000

**Current Tool Integration Pattern:** See `supervisor/nuclei.py` for reference on how external security tools are integrated.

### dashboard (React Frontend)

**Tech Stack:**
- Language: JavaScript/JSX
- Framework: React + Vite
- Key directories: `dashboard/src/`, `dashboard/src/components/`
- Package manager: pnpm

**Entry Point:** `src/App.jsx`

**How to Run:**
```bash
cd dashboard
npm run dev
```

**Port:** 3000

**Current Component Pattern:** See `Dashboard.jsx`, `SessionDetail.jsx` for multi-panel layouts with tool integrations.

## Files to Modify

| File | Service | What to Change |
|------|---------|---------------|
| `pyproject.toml` | supervisor | Add `pymetasploit3>=1.0.6` and pin `msgpack>=0.6,<1.0` to dependencies |
| `supervisor/api/main.py` | supervisor | Add new API routes for `/api/metasploit/*` endpoints |
| `dashboard/src/App.jsx` | dashboard | Add routing and navigation for Metasploit components |
| `dashboard/src/api.js` | dashboard | Add API client functions for Metasploit endpoints |
| `docker-compose.yml` | infrastructure | Add msfrpcd service container (optional, for easier deployment) |

## Files to Create

| File | Service | Purpose |
|------|---------|---------|
| `supervisor/metasploit.py` | supervisor | Main integration module (async wrappers, client management, operations) |
| `dashboard/src/components/MetasploitPanel.jsx` | dashboard | Main UI component with exploit browser, runner, session manager |
| `tests/test_metasploit.py` | supervisor | Unit tests for Metasploit integration |
| `tests/api/test_metasploit.py` | supervisor | API endpoint tests |

## Files to Reference

These files show patterns to follow:

| File | Pattern to Copy |
|------|----------------|
| `supervisor/nuclei.py` | External tool integration with async subprocess handling and result parsing |
| `supervisor/api/main.py` | FastAPI endpoint structure, authentication middleware, error handling |
| `dashboard/src/components/SessionDetail.jsx` | Multi-panel layout with tabs, real-time log streaming, action buttons |
| `dashboard/src/components/LogPanel.jsx` | Real-time streaming UI with filtering and search |
| `dashboard/src/api.js` | API client patterns with error handling |

## Patterns to Follow

### Async Tool Integration (from nuclei.py)

From `supervisor/nuclei.py`:

```python
async def run_nuclei_scan(
    target: str,
    templates: Optional[List[str]] = None,
    # ... other params
) -> Dict[str, Any]:
    """Run Nuclei scan asynchronously."""
    # Build command
    cmd = build_nuclei_command(...)

    # Execute with asyncio
    process = await asyncio.create_subprocess_exec(...)
    stdout, stderr = await process.communicate()

    # Parse results
    return await parse_nuclei_output(...)
```

**Key Points:**
- Use `asyncio` for all I/O operations
- Wrap synchronous library calls in `asyncio.to_thread()` for pymetasploit3
- Return structured dictionaries with consistent schema
- Handle errors gracefully with try/except and logging

### FastAPI Endpoint Pattern (from api/main.py)

From `supervisor/api/main.py`:

```python
@app.get("/sessions/{session_id}/findings/ctf", tags=["Findings"])
async def get_ctf_findings(session_id: str):
    """Get CTF findings for a session."""
    session = SESSIONS.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Read from session files
    findings_file = session.session_dir / "ctf_findings.json"
    if findings_file.exists():
        async with aiofiles.open(findings_file, "r") as f:
            content = await f.read()
            return json.loads(content)

    return []
```

**Key Points:**
- Use tags for API documentation grouping
- Validate session existence before operations
- Use `aiofiles` for async file I/O
- Return consistent error responses (404, 400, 500)
- Include docstrings for OpenAPI docs

### React Component with Tabs (from SessionDetail.jsx)

From `dashboard/src/components/SessionDetail.jsx`:

```jsx
const [activeTab, setActiveTab] = useState('overview');

// Tabs array
const tabs = [
  { id: 'overview', label: 'Overview', icon: Info },
  { id: 'logs', label: 'Logs', icon: FileText },
  // ...
];

// Tab buttons
<div className="flex gap-2 border-b border-gray-700">
  {tabs.map(tab => (
    <button
      key={tab.id}
      onClick={() => setActiveTab(tab.id)}
      className={activeTab === tab.id ? 'active-styles' : 'inactive-styles'}
    >
      <tab.icon />
      {tab.label}
    </button>
  ))}
</div>

// Tab content
{activeTab === 'logs' && <LogPanel sessionId={id} />}
```

**Key Points:**
- Use state for active tab management
- Icon + label pattern for tab buttons
- Conditional rendering for tab content
- Reusable sub-components for each tab

## Requirements

### Functional Requirements

#### FR1: Metasploit RPC Connection Management
- **Description**: Establish and maintain connection to msfrpcd service
- **Acceptance**:
  - Connection status endpoint returns healthy/unhealthy state
  - Auto-reconnect on connection loss
  - Credentials stored securely via environment variables

#### FR2: Exploit Discovery and Browsing
- **Description**: List and search available Metasploit exploits
- **Acceptance**:
  - API endpoint returns filtered exploit list (by type, platform, date)
  - Web UI displays searchable table with pagination
  - CLI command lists exploits with filtering options

#### FR3: Exploit Configuration and Execution
- **Description**: Configure exploit parameters and execute against targets
- **Acceptance**:
  - API endpoint accepts exploit ID and options, returns execution result
  - Web UI provides form for required/optional parameters
  - Validation of required parameters before execution
  - Execution returns session ID or failure reason

#### FR4: Session Management
- **Description**: List, interact with, and terminate active Metasploit sessions
- **Acceptance**:
  - API endpoint lists active sessions with metadata
  - Web UI displays sessions with status indicators
  - CLI can send commands to sessions and read output
  - WebSocket streams session output in real-time

#### FR5: Security Controls
- **Description**: Protect Metasploit access with authentication and audit logging
- **Acceptance**:
  - All Metasploit endpoints require authentication (same as other API endpoints)
  - Input validation prevents command injection
  - Rate limiting implemented to prevent abuse (e.g., max 10 exploit executions per minute per user)
  - All operations logged to audit trail
  - msfrpcd only accessible on localhost (127.0.0.1)

### Edge Cases

1. **msfrpcd Not Running** - API returns 503 Service Unavailable with clear error message; UI shows warning banner
2. **Exploit Execution Timeout** - Operations timeout after 300s (configurable); return timeout error with partial results
3. **RPC Token Timeout** - Default 300s token timeout may interrupt long-running operations; implement token refresh logic or configure extended timeout via msfrpcd `-t` flag
4. **Session Output Polling** - No automatic command completion signal; implement manual polling with 1s intervals, max 300 iterations
5. **SSL Certificate Warnings** - pymetasploit3 with self-signed certs; use `ssl=True` parameter without verification
6. **Large Exploit List** - 2000+ exploits; implement pagination (50 per page) and lazy loading

## Implementation Notes

### DO
- Follow the pattern in `supervisor/nuclei.py` for async tool integration
- Reuse existing authentication middleware from `supervisor/api/main.py`
- Use `asyncio.to_thread()` to wrap all pymetasploit3 synchronous calls
- Store msfrpcd credentials in environment variables (`MSF_RPC_PASSWORD`, `MSF_RPC_HOST`, `MSF_RPC_PORT`, `MSF_RPC_SSL`)
- Implement singleton pattern for `MsfRpcClient` to avoid multiple connections
- Add comprehensive error handling with specific exception types
- Use `httpx` for health check to msfrpcd before operations
- Sanitize all session output before returning to prevent XSS
- Implement rate limiting on exploit execution endpoints to prevent abuse

### DON'T
- Expose msfrpcd to external networks (bind to 127.0.0.1 only)
- Block event loop with synchronous pymetasploit3 calls
- Skip input validation on user-provided exploit options
- Hard-code msfrpcd credentials
- Create new tab/panel patterns - follow SessionDetail.jsx structure
- Use msgpack >= 1.0 (incompatible with pymetasploit3)

### Critical Dependencies

**msgpack Version Constraint**: pymetasploit3 1.0.6 uses deprecated `strict_map_key` parameter removed in msgpack 1.0+. Must pin:
```toml
"msgpack>=0.6,<1.0"
```

**msfrpcd Prerequisites**:
- Metasploit Framework installed
- PostgreSQL running (Metasploit database)
- Ruby runtime

## Development Environment

### Start Services

```bash
# Start msfrpcd (manual, or via Docker)
# -U: username (default: msf)
# -P: password (required)
# -p: port (default: 55553)
# -a: bind address (use 127.0.0.1 for localhost only)
# -f: run in foreground
# -t: token timeout in seconds (default: 300)
msfrpcd -U msf -P mypassword -p 55553 -a 127.0.0.1 -t 600 -f

# Start API server
uvicorn supervisor.api.main:app --reload --host 0.0.0.0 --port 8000

# Start dashboard
cd dashboard && npm run dev
```

### Service URLs
- Supervisor API: http://localhost:8000
- Dashboard: http://localhost:3000
- msfrpcd: localhost:55553 (not HTTP, RPC only)

### Required Environment Variables
- `MSF_RPC_PASSWORD`: Password for msfrpcd authentication (required)
- `MSF_RPC_HOST`: msfrpcd host (default: 127.0.0.1)
- `MSF_RPC_PORT`: msfrpcd port (default: 55553)
- `MSF_RPC_SSL`: Enable/disable SSL (default: true)
- `OPENAI_API_KEY` or `OPENROUTER_API_KEY`: Existing LLM API keys (unchanged)

## Success Criteria

The task is complete when:

1. [ ] pymetasploit3 dependency added to pyproject.toml with correct msgpack version constraint
2. [ ] `supervisor/metasploit.py` module created with async wrappers for exploit listing, execution, session management
3. [ ] API endpoints implemented: `/api/metasploit/status`, `/api/metasploit/exploits`, `/api/metasploit/exploits/{id}/execute`, `/api/metasploit/sessions`, `/api/metasploit/sessions/{id}/execute`
4. [ ] React component `MetasploitPanel.jsx` created with tabs for: Exploits, Sessions, Settings
5. [ ] WebSocket endpoint for session output streaming
6. [ ] All endpoints require authentication and validate inputs
7. [ ] No console errors in browser when using Metasploit UI
8. [ ] Existing tests still pass
9. [ ] New unit tests for `supervisor/metasploit.py` with >80% coverage
10. [ ] API tests for all Metasploit endpoints
11. [ ] Manual verification: Can browse exploits, execute sample exploit, view session output via Web UI
12. [ ] Documentation added to README or docs/ explaining Metasploit setup and usage

## QA Acceptance Criteria

**CRITICAL**: These criteria must be verified by the QA Agent before sign-off.

### Unit Tests
| Test | File | What to Verify |
|------|------|----------------|
| `test_msf_client_connection` | `tests/test_metasploit.py` | MsfRpcClient initializes with correct parameters |
| `test_list_exploits` | `tests/test_metasploit.py` | Exploit listing returns formatted list with name, description, rank |
| `test_execute_exploit_success` | `tests/test_metasploit.py` | Exploit execution with valid options returns session ID |
| `test_execute_exploit_missing_params` | `tests/test_metasploit.py` | Validation error raised for missing required parameters |
| `test_session_command_execution` | `tests/test_metasploit.py` | Command sent to session returns output |
| `test_msgpack_version` | `tests/test_metasploit.py` | Verify msgpack < 1.0 is installed (dependency check) |

### Integration Tests
| Test | Services | What to Verify |
|------|----------|----------------|
| `test_metasploit_status_endpoint` | supervisor API | GET `/api/metasploit/status` returns connection status |
| `test_list_exploits_endpoint` | supervisor API | GET `/api/metasploit/exploits` returns JSON array with pagination |
| `test_execute_exploit_endpoint` | supervisor API ↔ msfrpcd | POST `/api/metasploit/exploits/{id}/execute` triggers execution |
| `test_session_list_endpoint` | supervisor API ↔ msfrpcd | GET `/api/metasploit/sessions` returns active sessions |
| `test_session_command_endpoint` | supervisor API ↔ msfrpcd | POST `/api/metasploit/sessions/{id}/execute` sends command |
| `test_authentication_required` | supervisor API | All endpoints return 401 without auth token |

### End-to-End Tests
| Flow | Steps | Expected Outcome |
|------|-------|------------------|
| Browse Exploits | 1. Navigate to Metasploit panel 2. Click "Exploits" tab 3. Search for "windows" | Filtered list displays Windows exploits with details |
| Execute Exploit | 1. Select exploit 2. Fill required fields (RHOST, LHOST) 3. Click "Execute" | Success message with session ID or error details |
| Interact with Session | 1. Navigate to "Sessions" tab 2. Select active session 3. Type command in shell 4. Send | Command output appears in real-time via WebSocket |

### Browser Verification (Frontend)
| Page/Component | URL | Checks |
|----------------|-----|--------|
| MetasploitPanel | `http://localhost:3000/metasploit` | Component loads without errors, tabs render correctly |
| Exploit Browser | Tab: Exploits | Search box functional, table pagination works, exploit details modal opens |
| Session Manager | Tab: Sessions | Session list updates on refresh, shell input accepts commands |
| Status Indicator | All tabs | Connection status badge shows green (connected) or red (disconnected) |

### Database/File Verification
| Check | Query/Command | Expected |
|-------|---------------|----------|
| Dependency installed | `uv pip list | grep pymetasploit3` | pymetasploit3==1.0.6 |
| msgpack version | `uv pip list | grep msgpack` | msgpack>=0.6,<1.0 |
| Module imports | `python -c "from supervisor.metasploit import get_msf_client"` | No import errors |
| API docs generation | `http://localhost:8000/docs` | Metasploit endpoints appear in Swagger UI |

### Security Verification
| Check | How to Test | Expected |
|-------|-------------|----------|
| Authentication enforcement | `curl http://localhost:8000/api/metasploit/status` (no auth header) | 401 Unauthorized |
| Input validation | POST exploit with missing RHOST | 400 Bad Request with validation error |
| XSS prevention | Session output with `<script>alert(1)</script>` | Output sanitized in UI |
| Audit logging | Execute exploit, check logs | Operation logged with timestamp, user, action |

### QA Sign-off Requirements
- [ ] All unit tests pass (pytest, >80% coverage for metasploit.py)
- [ ] All integration tests pass (API endpoints functional)
- [ ] All E2E tests pass (browser flows work end-to-end)
- [ ] Browser verification complete (no console errors, UI responsive)
- [ ] Dependency verification complete (correct versions installed)
- [ ] Security checks pass (auth, validation, sanitization, logging)
- [ ] No regressions in existing functionality (Nuclei, sessions, configs still work)
- [ ] Code follows established patterns (nuclei.py, api/main.py)
- [ ] Documentation complete (README or docs/ updated with Metasploit setup)
- [ ] No security vulnerabilities introduced (OWASP Top 10 checks)

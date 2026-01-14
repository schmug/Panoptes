# Investigation: Dashboard Findings Not Displaying

## Executive Summary

The dashboard is not displaying vulnerability findings when running in **benchmark mode**. This is due to a missing storage call in the `VulnerabilitySubmissionHandler` that fails to write findings to the file that the API endpoints read from.

**Status:** Root cause identified
**Severity:** High - Core functionality broken in benchmark mode
**Fix Complexity:** Low - Single function needs additional storage call

---

## Root Cause

### The Bug

`VulnerabilitySubmissionHandler._log_vulnerability_submission()` in `supervisor/submissions/vulnerability.py` (lines 127-163) only writes to `vulnerabilities_found.log` but does **NOT** call `storage.log_vulnerability()` to write to `session_vulnerabilities.jsonl`.

The API endpoint `GET /sessions/{id}/findings/vulnerabilities` reads from `session_vulnerabilities.jsonl`, which is never populated in benchmark mode, causing the dashboard to show zero findings.

### Why This Happens

There are **two code paths** for vulnerability submission:

| Path | Mode | Flow | Storage File | Dashboard Shows |
|------|------|------|--------------|-----------------|
| **Triage** | Normal mode | `submit` → `triage_manager` → `TriageTools._log_vulnerability_submission()` | `session_vulnerabilities.jsonl` ✅ | ✅ Findings |
| **Direct** | Benchmark mode | `submit` → `VulnerabilitySubmissionHandler._log_vulnerability_submission()` | `vulnerabilities_found.log` only ❌ | ❌ Empty |

The triage path correctly calls `storage.log_vulnerability()` (line 848 in `triage/triage_tools.py`), but the benchmark mode path does not.

---

## Evidence

### 1. Code Comparison

**Working implementation (triage_tools.py:801-852):**
```python
async def _log_vulnerability_submission(self, payload: Dict[str, Any]) -> None:
    """Log vulnerability submission to both session-local and global storage."""
    # ... writes to vulnerabilities_found.log ...

    # Log to session vulnerability storage  <-- KEY DIFFERENCE
    storage = get_session_vulnerability_storage(self.session_dir.parent)
    session_id = self.session_dir.parent.name
    triager_id = getattr(self, "triager_id", "unknown")

    vuln_hash = await storage.log_vulnerability(payload, session_id, triager_id)
    logging.info(f"📝 Logged vulnerability {vuln_hash} to session storage")
```

**Broken implementation (submissions/vulnerability.py:127-163):**
```python
async def _log_vulnerability_submission(self, payload: Dict[str, Any]) -> None:
    """Log vulnerability submission to running vulnerability log file."""
    # ... writes to vulnerabilities_found.log ...

    # MISSING: No call to storage.log_vulnerability()
    # This is why session_vulnerabilities.jsonl is never written
```

### 2. API Data Flow

```
Nuclei Scan → submit tool → VulnerabilitySubmissionHandler.submit()
                                      ↓
                         _send_directly_to_slack()
                                      ↓
                         _log_vulnerability_submission()
                                      ↓
                         vulnerabilities_found.log  ← Only this gets written

                         session_vulnerabilities.jsonl  ← NEVER written in benchmark mode
                                      ↓
                         API: GET /sessions/{id}/findings/vulnerabilities
                                      ↓
                         Dashboard FindingsPanel  ← Shows empty because file doesn't exist
```

### 3. File Locations

| File | Purpose | Written By | Read By |
|------|---------|-----------|---------|
| `vulnerabilities_found.log` | Human-readable log | Both paths | Nothing (debug only) |
| `session_vulnerabilities.jsonl` | API data source | Triage path only ❌ | API `/findings/vulnerabilities` |
| `ctf_submissions.json` | CTF findings | CTF handler | API `/findings/ctf` |

### 4. Dashboard Layer Verified Working

- `FindingsPanel.jsx` correctly fetches from both endpoints using `Promise.all`
- Polls every 5 seconds
- Has proper error handling and empty state
- The dashboard is NOT the cause - confirmed by code review

### 5. API Layer Verified Working

- Endpoints correctly read from `session_vulnerabilities.jsonl`
- Returns empty array `{"vulnerabilities": []}` when file doesn't exist
- This is expected behavior - the issue is upstream

---

## Proposed Fix

### Option A: Add storage call to VulnerabilitySubmissionHandler (Recommended)

Add the missing `storage.log_vulnerability()` call to `supervisor/submissions/vulnerability.py`:

```python
async def _log_vulnerability_submission(self, payload: Dict[str, Any]) -> None:
    """Log vulnerability submission to both session-local and global storage."""
    # ... existing code to write vulnerabilities_found.log ...

    # Add: Log to session vulnerability storage (copy from triage_tools.py)
    from supervisor.vulnerability_storage import get_session_vulnerability_storage
    storage = get_session_vulnerability_storage(self.session_dir)
    session_id = self.session_dir.name
    submitter_id = "benchmark-mode"

    vuln_hash = await storage.log_vulnerability(payload, session_id, submitter_id)
    logging.info(f"📝 Logged vulnerability {vuln_hash} to session storage")
```

**Pros:**
- Minimal change (add ~10 lines)
- Follows existing pattern from triage_tools.py
- Fixes benchmark mode without affecting normal mode

**Cons:**
- Slight code duplication with triage_tools.py

### Option B: Extract shared logging function

Create a shared utility function used by both handlers.

**Pros:**
- DRY principle
- Single source of truth

**Cons:**
- More invasive change
- Higher risk of breaking existing triage flow

---

## Impact Assessment

### What's Broken
- Dashboard shows no vulnerability findings in benchmark mode
- `session_vulnerabilities.jsonl` file is never created
- API returns empty results for vulnerability endpoint

### What's Working
- CTF findings work correctly (different code path)
- Normal mode with triage enabled works correctly
- Nuclei scans execute and produce findings
- API endpoints function correctly
- Dashboard rendering works when data exists

### Risk Level
- **Low** - Fix is isolated to single function
- Does not affect CTF submission path
- Does not affect triage-enabled mode

---

## Verification Plan

After implementing the fix:

1. **Unit Test:** Verify `session_vulnerabilities.jsonl` is created after submission
2. **Integration Test:** Run benchmark mode session, check API returns findings
3. **E2E Test:** Confirm dashboard displays vulnerability count badge
4. **Regression Test:** Ensure triage mode still works correctly

---

## Related Files

| File | Role |
|------|------|
| `supervisor/submissions/vulnerability.py` | **BUG LOCATION** - Missing storage call |
| `supervisor/triage/triage_tools.py:801-852` | Reference implementation (correct) |
| `supervisor/vulnerability_storage.py` | Storage module with `log_vulnerability()` |
| `supervisor/api/main.py:572-617` | API endpoints (working correctly) |
| `dashboard/src/components/FindingsPanel.jsx` | Dashboard (working correctly) |

---

## Timeline

| Date | Activity |
|------|----------|
| 2026-01-14 | Initial investigation started |
| 2026-01-14 | Reproduced issue in benchmark mode |
| 2026-01-14 | Traced data flow from scan to dashboard |
| 2026-01-14 | Identified root cause in VulnerabilitySubmissionHandler |
| 2026-01-14 | Documented findings |

---

## Conclusion

The root cause is a **missing storage call** in `VulnerabilitySubmissionHandler._log_vulnerability_submission()`. The fix is straightforward: add the `storage.log_vulnerability()` call that exists in the triage version of this function. This is a low-risk, high-impact fix that will restore dashboard functionality in benchmark mode.

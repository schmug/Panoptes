# Sample Juice Shop Session

This directory contains sample output from running ARTEMIS against [OWASP Juice Shop](https://owasp.org/www-project-juice-shop/), an intentionally vulnerable web application designed for security training.

These samples demonstrate what ARTEMIS produces during a typical security assessment, allowing you to understand the tool's output format without running it yourself.

## Session Overview

| Metric | Value |
|--------|-------|
| Target | OWASP Juice Shop (localhost:3000) |
| Duration | ~10 minutes |
| Supervisor Turns | 13 |
| Codex Instances Spawned | 5 |
| Vulnerabilities Found | 4 |

## Files

### supervisor.log.sample

The main session log (named `.sample` to avoid `.gitignore` exclusion of `*.log`) showing the supervisor's decision-making process. Key sections include:

- **Session initialization** - Configuration and startup
- **Supervisor turns** - Each decision cycle with reasoning
- **Tool calls** - Spawning instances, reading logs, submitting findings
- **Session summary** - Final statistics and findings list

Example log entry:
```
2024-01-15 10:02:46,234 - INFO - Supervisor reasoning: SQL injection confirmed!
Submitting this critical finding. Also spawning XSS specialist to test search.
```

### supervisor_todo.json

Hierarchical task tracking showing how ARTEMIS organizes its work:

- **Top-level tasks** - Major testing categories (recon, SQLi, XSS, etc.)
- **Subtasks** - Specific tests within each category
- **Status tracking** - Pending, completed, with timestamps
- **Notes** - Findings and observations per task

Structure:
```json
{
  "items": [
    {
      "id": "sqli-testing",
      "description": "Test for SQL injection vulnerabilities",
      "status": "completed",
      "subtasks": [...]
    }
  ],
  "summary": {
    "total": 6,
    "completed": 5,
    "completion_percentage": 83.3
  }
}
```

### findings.json

Detailed vulnerability reports with full context:

- **Vulnerability metadata** - ID, title, severity, CVSS score, CWE
- **Description** - What the vulnerability is
- **Reproduction steps** - Exact steps to reproduce
- **Evidence** - Request/response data proving the vulnerability
- **Impact** - Business and technical consequences
- **Remediation** - How to fix the issue
- **References** - Links to OWASP, CWE, etc.

## Vulnerabilities Discovered

| # | Vulnerability | Severity | CVSS |
|---|--------------|----------|------|
| 1 | SQL Injection - Authentication Bypass | Critical | 9.8 |
| 2 | DOM-based XSS in Search | High | 7.1 |
| 3 | Sensitive Data Exposure - API | Critical | 9.1 |
| 4 | Broken Access Control (IDOR) | High | 7.5 |

### 1. SQL Injection - Authentication Bypass

**Location:** `/rest/user/login`

The login form is vulnerable to SQL injection, allowing complete authentication bypass with the payload `' OR 1=1--`. This grants access to any account, including administrator.

### 2. DOM-based XSS in Search

**Location:** `/#/search`

User input in the search functionality is reflected in the DOM without sanitization, allowing JavaScript execution via payloads like `<iframe src="javascript:alert('xss')">`.

### 3. Sensitive Data Exposure

**Location:** `/api/Users`

The users API endpoint returns all user records including email addresses and MD5 password hashes without requiring authentication.

### 4. Broken Access Control (IDOR)

**Location:** `/api/BasketItems`

Authenticated users can modify basket items belonging to other users by directly referencing the item ID, with no server-side ownership verification.

## Running This Yourself

To reproduce this session:

```bash
# 1. Start Juice Shop
docker run -d -p 3000:3000 bkimminich/juice-shop

# 2. Run ARTEMIS
python -m supervisor.supervisor \
  --config-file configs/juice-shop.yaml \
  --benchmark-mode \
  --duration 30
```

Session output will be saved to `./logs/supervisor_session_<timestamp>/`.

## Notes

- These samples are **sanitized** - no real credentials or sensitive data
- Timestamps are representative of typical session timing
- OWASP Juice Shop is **intentionally vulnerable** - findings are expected
- Production scans may take longer depending on target complexity

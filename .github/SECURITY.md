# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| main    | :white_check_mark: |

## Reporting a Vulnerability

We take security vulnerabilities seriously, especially given that Panoptes is a security testing tool.

**Please do not report security vulnerabilities through public GitHub issues.**

Instead, please report them via email to:

**github.retrial837@passmail.net**

Please include:

1. **Description** - A clear description of the vulnerability
2. **Steps to reproduce** - Detailed steps to reproduce the issue
3. **Impact** - What an attacker could achieve by exploiting this
4. **Affected components** - Which parts of the codebase are affected
5. **Suggested fix** - If you have one (optional)

### What to expect

- **Acknowledgment** - We'll acknowledge receipt within 48 hours
- **Updates** - We'll provide updates on our progress
- **Resolution** - We aim to resolve critical issues within 7 days
- **Credit** - We'll credit you in the fix (unless you prefer anonymity)

### Scope

The following are in scope:
- Path traversal vulnerabilities
- Authentication/authorization bypasses
- Remote code execution
- API security issues
- Secrets exposure
- Dependency vulnerabilities

Out of scope:
- Issues in third-party dependencies (report to upstream)
- Social engineering attacks
- Physical security issues

## Security Best Practices for Users

When running Panoptes:

1. **API Keys** - Never commit API keys; use environment variables
2. **Network isolation** - Run in isolated environments when testing
3. **Least privilege** - Use minimal permissions for target systems
4. **Logs** - Be aware that session logs may contain sensitive data

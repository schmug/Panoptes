# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Password visibility toggle for API keys in configuration modal
- Nuclei prescan integration, on-demand supervisor scans, and Docker image packaging. ([#7](https://github.com/schmug/Panoptes/issues/7))
- Cost tracking per session ([#148](https://github.com/schmug/Panoptes/pull/148))
- Ollama support for local LLM inference ([#143](https://github.com/schmug/Panoptes/pull/143))
- Settings page and prompt editor in dashboard ([#144](https://github.com/schmug/Panoptes/pull/144))
- Backend settings storage for API keys ([#142](https://github.com/schmug/Panoptes/pull/142))
- Visual config editor controls for TODO generation token limits and web search toggles. ([#175](https://github.com/schmug/Panoptes/pull/175))

### Changed
- Refactor API endpoints from monolithic main.py into 13 domain-specific routers (sessions, instances, configs, todos, notes, findings, costs, reports, settings, prompts, ollama, litellm, health) for improved maintainability and reduced file size by 94%

### Fixed
- Dependency version conflict for @tanstack/react-virtual
- SARIF export now includes session vulnerability storage and triage instance logs ([#171](https://github.com/schmug/Panoptes/pull/171))
- Security issues identified in code review ([#149](https://github.com/schmug/Panoptes/pull/149))
- API key passthrough to codex subprocess environment ([#141](https://github.com/schmug/Panoptes/pull/141))
- LiteLLM bypassed for dashboard-provided API keys to ensure proper passthrough
- OpenRouter wildcard passthrough for any model ([#140](https://github.com/schmug/Panoptes/pull/140))
- Codex CLI arguments updated to match current version ([#139](https://github.com/schmug/Panoptes/pull/139))
- TODO generation retries with a smaller token budget on OpenRouter credit limits. ([#175](https://github.com/schmug/Panoptes/pull/175))
- Web search now uses stored OpenAI keys and skips when none are configured. ([#175](https://github.com/schmug/Panoptes/pull/175))

## Guidelines for Maintaining This Changelog

### When to Update
- **Before creating a PR**: Add your changes under the `[Unreleased]` section
- **When releasing**: Move unreleased changes to a new version section with the release date

### What to Include
Document all notable changes that affect users or developers:
- **Added**: New features, capabilities, or configuration options
- **Changed**: Changes to existing functionality or behavior
- **Deprecated**: Features marked for removal in future versions
- **Removed**: Removed features or capabilities
- **Fixed**: Bug fixes and security patches
- **Security**: Security vulnerabilities and fixes (call out separately)

### What NOT to Include
- Internal refactorings that don't change behavior
- Documentation-only changes (unless they document new features)
- Dependency updates (unless they fix a security issue or enable a new feature)
- Test additions/changes (unless they're part of a feature)

### Format Guidelines
- Use present tense ("Add feature" not "Added feature")
- Reference PR numbers with links: `([#123](https://github.com/schmug/Panoptes/pull/123))`
- Reference issues where relevant: `(fixes #456)`
- Group related changes together
- Order by impact: user-facing features first, then fixes, then internal changes
- Be concise but descriptive enough that users understand the impact

### Example Entry
```markdown
## [1.2.0] - 2026-01-15

### Added
- Real-time log streaming with severity filtering ([#150](https://github.com/schmug/Panoptes/pull/150))
- Support for custom timeout configurations per instance type

### Fixed
- Dashboard crashes when viewing large session logs ([#151](https://github.com/schmug/Panoptes/pull/151))
- Memory leak in context summarization (fixes #148)

### Security
- Sanitize user input in configuration files ([#152](https://github.com/schmug/Panoptes/pull/152))
```

### Creating a Release
When ready to release a version:

1. Update the changelog:
   ```markdown
   ## [1.2.0] - 2026-01-15
   [Move all Unreleased entries here]

   ## [Unreleased]
   [Empty - ready for next changes]
   ```

2. Create a git tag:
   ```bash
   git tag -a v1.2.0 -m "Release version 1.2.0"
   git push origin v1.2.0
   ```

3. Create a GitHub release using the changelog content

---

[Unreleased]: https://github.com/schmug/Panoptes/compare/main...HEAD

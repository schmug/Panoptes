# Multi-Branch PR Workflow

This guide covers the optimal workflow for managing multiple parallel PRs from worktrees.

## Overview

When working with 5-10 parallel branches via git worktrees, the traditional PR workflow creates bottlenecks:
- Each PR must be rebased against main after the previous merges
- CI runs again after each rebase
- Manual intervention required at each step

**Solutions:**
1. **Auto-merge** - Works on all repos (recommended for personal accounts)
2. **Merge queue** - Requires organization-owned repo (free for public repos)

---

## Auto-Merge (Works on All Repos)

Auto-merge is the simplest solution and works on personal accounts. PRs merge automatically when CI passes.

### Enable Auto-Merge on PRs

```bash
# Create PR with auto-merge enabled
gh pr create --fill
gh pr merge --squash --auto

# Or enable auto-merge on existing PRs
gh pr merge <PR_NUMBER> --squash --auto
```

### Batch Enable for All Your PRs

```bash
# Enable auto-merge on all your open PRs
gh pr list --author @me --json number --jq '.[].number' | \
  xargs -I {} gh pr merge {} --squash --auto
```

### Workflow

```
PR #1 ──► CI passes ──► Auto-merges
PR #2 ──► CI passes ──► Conflict! ──► Rebase ──► CI ──► Auto-merges
PR #3 ──► CI passes ──► Auto-merges
```

**Trade-off:** You still need to manually rebase PRs that conflict after earlier PRs merge. But the merge itself is automatic.

### Minimize Rebasing with Domain Separation

Structure worktrees to touch different files:

```bash
git worktree add ../panoptes-api feat/api          # supervisor/api/
git worktree add ../panoptes-dash feat/dashboard   # dashboard/
git worktree add ../panoptes-docs feat/docs        # docs/
```

PRs touching different directories merge without conflicts = no rebasing needed.

---

## Merge Queue (Organization Repos Only)

> **Note:** Merge queue requires an organization-owned repository. It's free for public repos in organizations, or requires GitHub Enterprise Cloud for private repos.

### How Merge Queue Works

```
                    ┌─────────────┐
     PR #1 ────────►│             │
     PR #2 ────────►│ Merge Queue │────► main
     PR #3 ────────►│             │
                    └─────────────┘
                          │
                          ▼
               Automatic rebase + CI
               for each PR in order
```

1. You add PRs to the merge queue
2. GitHub automatically rebases each PR against the latest main
3. CI runs on the rebased code
4. If CI passes, PR is merged automatically
5. Next PR in queue is processed

## Setup

### 1. CI Configuration (Already Done)

The CI workflow includes `merge_group` trigger:

```yaml
on:
  push:
    branches: [main]
  pull_request:
    branches: [main]
  merge_group:
    types: [checks_requested]  # Triggered by merge queue
```

### 2. Enable Merge Queue

Run the setup script:

```bash
./scripts/setup-merge-queue.sh
```

Or configure manually at: https://github.com/schmug/Panoptes/settings/rules

### Key Settings

| Setting | Recommended Value | Why |
|---------|-------------------|-----|
| **Min entries to merge** | 1 | Don't wait for multiple PRs |
| **Max entries to build** | 5 | Parallel CI runs |
| **Max entries to merge** | 5 | Batch merges if all green |
| **Wait time** | 5 minutes | Allow batching of rapid additions |
| **Grouping strategy** | ALLGREEN | Merge all passing PRs together |
| **Merge method** | SQUASH | Clean commit history |

## Daily Workflow

### Creating PRs from Worktrees

```bash
# From each worktree, create PR with auto-merge queue
cd ../panoptes-feature-a
gh pr create --fill
gh pr merge --squash --merge-queue

cd ../panoptes-feature-b
gh pr create --fill
gh pr merge --squash --merge-queue

# ... repeat for all worktrees
```

### Batch Add Existing PRs to Queue

```bash
# Add all your open PRs to the merge queue
gh pr list --author @me --json number --jq '.[].number' | \
  xargs -I {} gh pr merge {} --squash --merge-queue
```

### Monitor Queue Status

```bash
# View merge queue
gh api repos/schmug/Panoptes/merge-queue

# Check your PR status
gh pr status

# View specific PR in queue
gh pr view <number>
```

## Optimizing for Parallel Work

### Structure Worktrees by Domain

Minimize conflicts by organizing worktrees around independent areas:

```bash
# Create worktrees for different domains
git worktree add ../panoptes-api feat/api-updates        # API changes
git worktree add ../panoptes-dashboard feat/dashboard    # Frontend only
git worktree add ../panoptes-supervisor feat/supervisor  # Core logic
git worktree add ../panoptes-docs feat/documentation     # Docs only
```

### Conflict-Free Merging

PRs that touch different files merge without rebasing:

```
feat/api-updates     → supervisor/api/
feat/dashboard       → dashboard/
feat/documentation   → docs/
                         ↓
              All merge to main without conflicts
              (no rebase needed, parallel CI)
```

### Dependent Changes

For stacked/dependent changes, use sequential PRs:

```bash
# Base feature
gh pr create --base main --head feat/base --title "Base feature"

# Dependent feature (stacked on top)
gh pr create --base feat/base --head feat/dependent --title "Dependent feature"
```

## Troubleshooting

### PR Stuck in Queue

```bash
# Check CI status
gh pr checks <number>

# Remove from queue and re-add
gh pr merge <number> --disable-auto
gh pr merge <number> --squash --merge-queue
```

### Merge Conflicts in Queue

If a PR in the queue conflicts with a recently merged PR:

1. GitHub automatically removes it from the queue
2. Rebase locally: `git rebase origin/main`
3. Push and re-add to queue

### CI Timeout in Queue

Increase the timeout in ruleset settings, or optimize CI:

```yaml
# In CI workflow, cancel redundant runs
concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: true
```

## Alternative: Auto-Merge Without Queue

For repos without merge queue, use auto-merge:

```bash
# Auto-merge when CI passes (still sequential)
gh pr merge <number> --squash --auto
```

This still requires manual rebase after conflicts, but merges automatically when CI passes.

## Quick Reference

```bash
# Add to merge queue
gh pr merge <PR> --squash --merge-queue

# Add all your PRs to queue
gh pr list --author @me -q '.[].number' --json number | xargs -I {} gh pr merge {} --squash --merge-queue

# Check queue
gh api repos/schmug/Panoptes/merge-queue

# Remove from queue
gh pr merge <PR> --disable-auto

# Create PR and immediately queue
gh pr create --fill && gh pr merge --squash --merge-queue
```

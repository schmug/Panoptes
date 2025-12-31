#!/bin/bash
# Set up git hooks for this repository
# Run once after cloning: ./scripts/setup-hooks.sh

set -e

REPO_ROOT="$(git rev-parse --show-toplevel)"
HOOKS_DIR="$REPO_ROOT/.git/hooks"
SCRIPTS_HOOKS="$REPO_ROOT/scripts/hooks"

echo "🔧 Setting up git hooks..."

# Install pre-push hook
if [ -f "$SCRIPTS_HOOKS/pre-push" ]; then
    ln -sf "$SCRIPTS_HOOKS/pre-push" "$HOOKS_DIR/pre-push"
    chmod +x "$HOOKS_DIR/pre-push"
    echo "  ✅ pre-push hook installed"
fi

# Install pre-commit hook (branch protection)
if [ -f "$SCRIPTS_HOOKS/pre-commit" ]; then
    ln -sf "$SCRIPTS_HOOKS/pre-commit" "$HOOKS_DIR/pre-commit"
    chmod +x "$HOOKS_DIR/pre-commit"
    echo "  ✅ pre-commit hook installed"
fi

echo ""
echo "✅ Git hooks set up successfully!"
echo ""
echo "Hooks installed:"
echo "  - pre-push: Runs ./scripts/check.sh before pushing"
echo ""
echo "To bypass hooks (not recommended): git push --no-verify"

#!/bin/bash
# Setup merge queue for Panoptes repository
# Run this script to configure GitHub merge queue via CLI

set -e

REPO="schmug/Panoptes"
RULESET_FILE=".github/merge-queue-ruleset.json"

echo "=== Merge Queue Setup for $REPO ==="
echo ""

# Check if gh is authenticated
if ! gh auth status &>/dev/null; then
    echo "Error: Not authenticated with GitHub CLI"
    echo "Run: gh auth login"
    exit 1
fi

echo "Choose setup method:"
echo "  1) Create ruleset via API (recommended)"
echo "  2) Show manual UI instructions"
echo ""
read -p "Enter choice [1/2]: " choice

case $choice in
    1)
        echo ""
        echo "Creating ruleset via GitHub API..."

        # Create the ruleset
        gh api repos/$REPO/rulesets \
            --method POST \
            --input "$RULESET_FILE" \
            && echo "✓ Ruleset created successfully!" \
            || echo "✗ Failed to create ruleset (may require admin permissions)"
        ;;
    2)
        echo ""
        echo "=== Manual Setup Instructions ==="
        echo ""
        echo "1. Go to: https://github.com/$REPO/settings/rules"
        echo ""
        echo "2. Click 'New ruleset' → 'New branch ruleset'"
        echo ""
        echo "3. Configure the ruleset:"
        echo "   - Name: 'Main Branch Protection with Merge Queue'"
        echo "   - Enforcement: Active"
        echo "   - Target: Default branch (main)"
        echo ""
        echo "4. Add rules:"
        echo ""
        echo "   [✓] Require status checks to pass"
        echo "       - Add 'CI Success' as required check"
        echo "       - Uncheck 'Require branches to be up to date'"
        echo ""
        echo "   [✓] Require merge queue"
        echo "       - Merge method: Squash"
        echo "       - Min entries to merge: 1"
        echo "       - Max entries to merge: 5"
        echo "       - Max entries to build: 5"
        echo "       - Wait time: 5 minutes"
        echo "       - Grouping: All green"
        echo "       - Timeout: 30 minutes"
        echo ""
        echo "5. Click 'Create' to save"
        ;;
    *)
        echo "Invalid choice"
        exit 1
        ;;
esac

echo ""
echo "=== Quick Reference Commands ==="
echo ""
echo "# Add PRs to merge queue"
echo "gh pr merge <PR_NUMBER> --squash --merge-queue"
echo ""
echo "# Add multiple PRs to queue at once"
echo "for pr in 1 2 3 4 5; do gh pr merge \$pr --squash --merge-queue; done"
echo ""
echo "# Check queue status"
echo "gh api repos/$REPO/merge-queue"
echo ""
echo "# Auto-merge when checks pass (no queue)"
echo "gh pr merge <PR_NUMBER> --squash --auto"
echo ""

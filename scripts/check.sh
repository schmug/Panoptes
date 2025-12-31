#!/bin/bash
# Run all CI checks locally before pushing
# Usage: ./scripts/check.sh [--fix]

set -e

FIX_MODE=false
if [[ "$1" == "--fix" ]]; then
    FIX_MODE=true
    echo "🔧 Running in fix mode..."
fi

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🐍 Python Checks"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

if $FIX_MODE; then
    echo "→ Fixing lint issues..."
    uv run ruff check . --fix || true
    echo "→ Formatting..."
    uv run ruff format .
else
    echo "→ Checking lint..."
    uv run ruff check .
    echo "→ Checking format..."
    uv run ruff format --check .
fi

echo "→ Type checking..."
uv run mypy supervisor/ --ignore-missing-imports

echo "→ Running tests..."
uv run pytest -v --tb=short

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🦀 Rust Checks"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

echo "→ Running clippy..."
cargo clippy --manifest-path codex-rs/Cargo.toml --all-targets --all-features -- \
    -A clippy::unwrap_used \
    -A clippy::expect_used

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📊 Dashboard Checks"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

cd dashboard

if $FIX_MODE; then
    echo "→ Fixing lint issues..."
    npm run lint -- --fix || true
else
    echo "→ Checking lint..."
    npm run lint
fi

echo "→ Building..."
npm run build

cd ..

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ All checks passed!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

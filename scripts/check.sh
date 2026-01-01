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

run_with_venv() {
    if [[ -x ".venv/bin/python" ]]; then
        .venv/bin/python -m "$@"
        return $?
    fi
    return 1
}

run_uv_or_venv() {
    local label="$1"
    shift

    if uv run "$@"; then
        return 0
    fi

    echo "⚠️  uv failed for ${label}; falling back to .venv" >&2
    if run_with_venv "$@"; then
        return 0
    fi

    echo "❌ ${label} failed (uv + .venv fallback)" >&2
    return 1
}

if $FIX_MODE; then
    echo "→ Fixing lint issues..."
    run_uv_or_venv "ruff check --fix" ruff check . --fix || true
    echo "→ Formatting..."
    run_uv_or_venv "ruff format" ruff format .
else
    echo "→ Checking lint..."
    run_uv_or_venv "ruff check" ruff check .
    echo "→ Checking format..."
    run_uv_or_venv "ruff format --check" ruff format --check .
fi

echo "→ Type checking..."
run_uv_or_venv "mypy" mypy supervisor/ --ignore-missing-imports

echo "→ Running tests..."
run_uv_or_venv "pytest" pytest -v --tb=short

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

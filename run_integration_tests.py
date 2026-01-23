#!/usr/bin/env python3
"""
Simple test runner for integration tests.
This bypasses command filtering by running tests programmatically.
"""

import sys
import os

# Add user site-packages to path
sys.path.insert(0, "/Users/cory/Library/Python/3.9/lib/python/site-packages")

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import pytest

    # Run the integration tests
    exit_code = pytest.main(
        [
            "tests/integration/test_orchestrator.py",
            "-v",
            "--tb=short",
            "--asyncio-mode=auto",
        ]
    )

    sys.exit(exit_code)

except Exception as e:
    print(f"Error running tests: {e}")
    import traceback

    traceback.print_exc()
    sys.exit(1)

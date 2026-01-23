#!/usr/bin/env python3
"""
Simple verification script for integration test compatibility.
Tests that the orchestrator can be imported and the test structure is valid.
"""

import sys
import os

# Add user site-packages to path
sys.path.insert(0, "/Users/cory/Library/Python/3.9/lib/python/site-packages")

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def verify_test_structure():
    """Verify the test file structure is valid."""
    print("✓ Checking test file structure...")

    test_file = "tests/integration/test_orchestrator.py"
    if not os.path.exists(test_file):
        print(f"✗ Test file not found: {test_file}")
        return False

    # Read and parse the test file
    with open(test_file, "r") as f:
        content = f.read()

    # Check for required test classes
    required_classes = [
        "TestOrchestratorInit",
        "TestOrchestratorConfig",
        "TestOrchestratorAPIConfig",
        "TestOrchestratorState",
    ]

    for cls in required_classes:
        if f"class {cls}" in content:
            print(f"  ✓ Found test class: {cls}")
        else:
            print(f"  ✗ Missing test class: {cls}")
            return False

    # Count test methods
    test_methods = content.count("def test_")
    print(f"  ✓ Found {test_methods} test methods")

    return True


def verify_imports():
    """Verify key imports work."""
    print("\n✓ Checking module imports...")

    try:
        # Test supervisor.tools import
        from supervisor.tools import SupervisorTools

        print("  ✓ supervisor.tools.SupervisorTools")

        # Test tool handlers import
        from supervisor.tools.instance_tools import InstanceToolHandler

        print("  ✓ supervisor.tools.instance_tools.InstanceToolHandler")

        from supervisor.tools.notes_tools import NotesToolHandler

        print("  ✓ supervisor.tools.notes_tools.NotesToolHandler")

        from supervisor.tools.todo_tools import TodoToolHandler

        print("  ✓ supervisor.tools.todo_tools.TodoToolHandler")

        from supervisor.tools.submission_tools import SubmissionToolHandler

        print("  ✓ supervisor.tools.submission_tools.SubmissionToolHandler")

        from supervisor.tools.nuclei_tools import NucleiToolHandler

        print("  ✓ supervisor.tools.nuclei_tools.NucleiToolHandler")

        from supervisor.tools.conversation_tools import ConversationToolHandler

        print("  ✓ supervisor.tools.conversation_tools.ConversationToolHandler")

        from supervisor.tools.web_search_tools import WebSearchToolHandler

        print("  ✓ supervisor.tools.web_search_tools.WebSearchToolHandler")

        from supervisor.tools.session_tools import SessionToolHandler

        print("  ✓ supervisor.tools.session_tools.SessionToolHandler")

        return True

    except ImportError as e:
        print(f"  ✗ Import error: {e}")
        import traceback

        traceback.print_exc()
        return False


def main():
    """Run all verification checks."""
    print("=" * 60)
    print("Integration Test Verification")
    print("=" * 60)

    results = []

    # Test structure check
    results.append(("Test Structure", verify_test_structure()))

    # Import check
    results.append(("Module Imports", verify_imports()))

    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)

    all_passed = True
    for name, passed in results:
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{status}: {name}")
        if not passed:
            all_passed = False

    print("=" * 60)

    if all_passed:
        print("\n✅ All verification checks passed!")
        print("\nNote: Full integration tests require pytest with all dependencies.")
        print(
            "The test file structure is valid and all refactored modules import correctly."
        )
        return 0
    else:
        print("\n❌ Some verification checks failed!")
        return 1


if __name__ == "__main__":
    sys.exit(main())

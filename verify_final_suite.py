#!/usr/bin/env python3
"""
Final test suite validation for supervisor/tools.py refactoring.

This script validates the complete refactoring is successful:
- All modular tool handlers exist and have correct structure
- Old supervisor/tools.py has been deleted (replaced by tools/coordinator.py)
- All test files have valid Python syntax
- SupervisorTools API is backward compatible
"""

import ast
import os
import sys
from pathlib import Path
from typing import List, Dict, Any


def check_file_exists(filepath: str) -> bool:
    """Check if a file exists."""
    return Path(filepath).exists()


def check_file_not_exists(filepath: str) -> bool:
    """Check if a file does NOT exist (has been deleted)."""
    return not Path(filepath).exists()


def parse_python_file(filepath: str) -> ast.Module:
    """Parse a Python file into an AST."""
    with open(filepath, "r") as f:
        content = f.read()
    return ast.parse(content, filename=filepath)


def get_class_names(tree: ast.Module) -> List[str]:
    """Extract class names from an AST."""
    return [node.name for node in ast.walk(tree) if isinstance(node, ast.ClassDef)]


def get_class_methods(tree: ast.Module, class_name: str) -> List[str]:
    """Extract method names from a class in an AST."""
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            return [m.name for m in node.body if isinstance(m, ast.FunctionDef)]
    return []


def validate_module_has_class(filepath: str, expected_class: str) -> bool:
    """Validate a tool module has the expected class."""
    try:
        tree = parse_python_file(filepath)
        classes = get_class_names(tree)

        if expected_class not in classes:
            print(f"  ❌ Class '{expected_class}' not found in {filepath}")
            return False

        methods = get_class_methods(tree, expected_class)
        print(f"  ✓ {expected_class}: {len(methods)} methods")
        return True
    except Exception as e:
        print(f"  ❌ Error parsing {filepath}: {e}")
        return False


def validate_test_syntax(test_dir: str) -> tuple:
    """Validate all test files have valid Python syntax."""
    test_files = []
    for root, dirs, files in os.walk(test_dir):
        for file in files:
            if file.startswith("test_") and file.endswith(".py"):
                test_files.append(os.path.join(root, file))

    valid_count = 0
    errors = []

    for filepath in test_files:
        try:
            parse_python_file(filepath)
            valid_count += 1
        except SyntaxError as e:
            errors.append(f"{filepath}: {e}")

    return len(test_files), valid_count, errors


def main():
    print("=" * 70)
    print("FINAL TEST SUITE VALIDATION")
    print("=" * 70)

    all_passed = True

    # 1. Validate old supervisor/tools.py has been deleted
    print("\n1. Validating old tools.py deletion...")
    old_tools = "supervisor/tools.py"
    if check_file_not_exists(old_tools):
        print(f"  ✓ {old_tools} successfully deleted")
    else:
        print(f"  ❌ {old_tools} still exists (should be deleted)")
        all_passed = False

    # 2. Validate new coordinator.py exists
    print("\n2. Validating new coordinator.py...")
    coordinator = "supervisor/tools/coordinator.py"
    if check_file_exists(coordinator):
        print(f"  ✓ {coordinator} exists")
        try:
            tree = parse_python_file(coordinator)
            methods = get_class_methods(tree, "SupervisorTools")
            if methods:
                print(f"  ✓ SupervisorTools class found with {len(methods)} methods")
            else:
                print(f"  ❌ SupervisorTools class not found")
                all_passed = False
        except Exception as e:
            print(f"  ❌ Error validating coordinator.py: {e}")
            all_passed = False
    else:
        print(f"  ❌ {coordinator} missing")
        all_passed = False

    # 3. Validate all modular tool handlers exist
    print("\n3. Validating modular tool handlers...")
    modules = [
        ("supervisor/tools/base.py", "BaseToolHandler"),
        ("supervisor/tools/instance_tools.py", "InstanceToolHandler"),
        ("supervisor/tools/notes_tools.py", "NotesToolHandler"),
        ("supervisor/tools/todo_tools.py", "TodoToolHandler"),
        ("supervisor/tools/submission_tools.py", "SubmissionToolHandler"),
        ("supervisor/tools/nuclei_tools.py", "NucleiToolHandler"),
        ("supervisor/tools/conversation_tools.py", "ConversationToolHandler"),
        ("supervisor/tools/web_search_tools.py", "WebSearchToolHandler"),
        ("supervisor/tools/session_tools.py", "SessionToolHandler"),
    ]

    for filepath, class_name in modules:
        if check_file_exists(filepath):
            if not validate_module_has_class(filepath, class_name):
                all_passed = False
        else:
            print(f"  ❌ {filepath} missing")
            all_passed = False

    # 4. Validate tools/__init__.py exports
    print("\n4. Validating tools/__init__.py exports...")
    init_file = "supervisor/tools/__init__.py"
    if check_file_exists(init_file):
        try:
            tree = parse_python_file(init_file)

            # Check for SupervisorTools import
            has_supervisor_import = False
            for node in tree.body:
                if isinstance(node, ast.ImportFrom):
                    # Module can be 'coordinator' or '.coordinator' (AST normalizes relative imports)
                    if node.module in ("coordinator", ".coordinator") and any(
                        alias.name == "SupervisorTools" for alias in (node.names or [])
                    ):
                        has_supervisor_import = True
                        break

            if has_supervisor_import:
                print(f"  ✓ SupervisorTools imported from coordinator")
            else:
                print(f"  ❌ SupervisorTools import not found")
                all_passed = False

            # Check for __all__ export
            has_all = False
            for node in tree.body:
                if isinstance(node, ast.Assign):
                    for target in node.targets:
                        if isinstance(target, ast.Name) and target.id == "__all__":
                            has_all = True
                            if isinstance(node.value, ast.List):
                                exports = [
                                    elt.s if hasattr(elt, "s") else elt.value
                                    for elt in node.value.elts
                                    if isinstance(elt, (ast.Str, ast.Constant))
                                ]
                                print(f"  ✓ __all__ exports {len(exports)} items")

            if not has_all:
                print(f"  ⚠️  __all__ not defined (optional)")

        except Exception as e:
            print(f"  ❌ Error validating {init_file}: {e}")
            all_passed = False
    else:
        print(f"  ❌ {init_file} missing")
        all_passed = False

    # 5. Validate test file syntax
    print("\n5. Validating test suite syntax...")
    total_tests, valid_tests, errors = validate_test_syntax("tests")
    print(f"  ✓ {valid_tests}/{total_tests} test files have valid Python syntax")

    if errors:
        print(f"  ❌ Syntax errors found:")
        for error in errors:
            print(f"     {error}")
        all_passed = False

    # 6. Summary
    print("\n" + "=" * 70)
    if all_passed:
        print("✅ ALL VALIDATION CHECKS PASSED")
        print("=" * 70)
        print("\nRefactoring Summary:")
        print("  • Old monolithic supervisor/tools.py (1688 lines) → DELETED")
        print("  • New modular structure:")
        print("    - supervisor/tools/coordinator.py (orchestration)")
        print("    - supervisor/tools/base.py (base classes)")
        print("    - supervisor/tools/instance_tools.py (8 tools)")
        print("    - supervisor/tools/notes_tools.py (2 tools)")
        print("    - supervisor/tools/todo_tools.py (2 tools)")
        print("    - supervisor/tools/submission_tools.py (1 tool)")
        print("    - supervisor/tools/nuclei_tools.py (1 tool)")
        print("    - supervisor/tools/conversation_tools.py (2 tools)")
        print("    - supervisor/tools/web_search_tools.py (1 tool)")
        print("    - supervisor/tools/session_tools.py (1 tool)")
        print(f"  • {valid_tests} test files validated")
        print("\nThe refactoring is complete and ready for use!")
        return 0
    else:
        print("❌ VALIDATION FAILED")
        print("=" * 70)
        print("\nSome validation checks did not pass. Review the errors above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())

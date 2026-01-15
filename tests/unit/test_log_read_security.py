import os
import tempfile
from pathlib import Path
import pytest
from supervisor.utils.file import read_last_lines_sync

def test_read_last_lines_sync_empty_file():
    with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
        pass

    path = Path(f.name)
    try:
        lines = read_last_lines_sync(path, 10)
        assert lines == []
    finally:
        os.remove(path)

def test_read_last_lines_sync_small_file():
    with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
        f.write("Line 1\nLine 2\nLine 3\n")

    path = Path(f.name)
    try:
        lines = read_last_lines_sync(path, 2)
        # Note: behavior of readlines() includes newlines, but our function might strip them or not depending on implementation.
        # Let's check the implementation. It splits by buffer.rindex(b"\n") and decodes.
        # It adds lines without the trailing newline character.
        assert lines == ["Line 2", "Line 3"]

        lines = read_last_lines_sync(path, 5)
        assert lines == ["Line 1", "Line 2", "Line 3"]
    finally:
        os.remove(path)

def test_read_last_lines_sync_large_file():
    # Create a file larger than the chunk size (8192)
    # 1000 lines of ~10 chars = 10000 bytes > 8192
    with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
        for i in range(1000):
            f.write(f"Line {i}\n")

    path = Path(f.name)
    try:
        lines = read_last_lines_sync(path, 5)
        expected = [f"Line {i}" for i in range(995, 1000)]
        assert lines == expected

        # Test boundary conditions
        lines = read_last_lines_sync(path, 1005) # More than file has
        assert len(lines) == 1000
        assert lines[0] == "Line 0"
        assert lines[-1] == "Line 999"
    finally:
        os.remove(path)

def test_read_last_lines_sync_no_trailing_newline():
    with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
        f.write("Line 1\nLine 2")

    path = Path(f.name)
    try:
        lines = read_last_lines_sync(path, 2)
        assert lines == ["Line 1", "Line 2"]
    finally:
        os.remove(path)

if __name__ == "__main__":
    # Manually run tests if executed as script
    try:
        test_read_last_lines_sync_empty_file()
        test_read_last_lines_sync_small_file()
        test_read_last_lines_sync_large_file()
        test_read_last_lines_sync_no_trailing_newline()
        print("All tests passed!")
    except AssertionError as e:
        print(f"Test failed: {e}")
        exit(1)

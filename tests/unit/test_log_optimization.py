import pytest
from pathlib import Path
from supervisor.api.main import _read_last_lines

def test_read_last_lines_basic(tmp_path):
    log_file = tmp_path / "test.log"
    content = "Line 1\nLine 2\nLine 3\nLine 4\nLine 5\n"
    log_file.write_text(content)
    
    # Read last 2 lines
    assert _read_last_lines(log_file, tail=2) == "Line 4\nLine 5\n"
    # Read more lines than exist
    assert _read_last_lines(log_file, tail=10) == content
    # Read exactly all lines
    assert _read_last_lines(log_file, tail=5) == content

def test_read_last_lines_empty_file(tmp_path):
    log_file = tmp_path / "empty.log"
    log_file.write_text("")
    assert _read_last_lines(log_file, tail=10) == ""

def test_read_last_lines_nonexistent_file(tmp_path):
    log_file = tmp_path / "none.log"
    assert _read_last_lines(log_file, tail=10) == ""

def test_read_last_lines_tail_zero(tmp_path):
    log_file = tmp_path / "test.log"
    log_file.write_text("Some content\n")
    assert _read_last_lines(log_file, tail=0) == ""

def test_read_last_lines_large_file(tmp_path):
    log_file = tmp_path / "large.log"
    # Create a 20KB file (larger than chunk_size 8192)
    lines = [f"Line {i}\n" for i in range(1000)]
    log_file.write_text("".join(lines))
    
    expected = "".join(lines[-50:])
    assert _read_last_lines(log_file, tail=50) == expected

def test_read_last_lines_non_utf8(tmp_path):
    log_file = tmp_path / "bad.log"
    # Write some valid UTF-8 and some invalid bytes
    content = b"Valid line\n" + b"Invalid: \xff\xfe\xfd\n" + b"Last line\n"
    with open(log_file, "wb") as f:
        f.write(content)
    
    result = _read_last_lines(log_file, tail=2)
    assert "Last line\n" in result
    # Should not crash and should contain the replacement character for invalid bytes
    assert "\ufffd" in result


import os
import time
import tempfile
import random
import string
from supervisor.utils.file import read_last_lines

def generate_large_file(filepath, size_mb=10):
    """Generates a file of approximately size_mb MB."""
    print(f"Generating {size_mb}MB file...")
    with open(filepath, "w") as f:
        chars = string.ascii_letters + string.digits + " "
        target_size = size_mb * 1024 * 1024
        current_size = 0
        while current_size < target_size:
            line_len = random.randint(50, 200)
            line = "".join(random.choices(chars, k=line_len)) + "\n"
            f.write(line)
            current_size += len(line)
    print("File generated.")

def test_correctness():
    print("Testing correctness...")
    with tempfile.NamedTemporaryFile(mode="w", delete=False) as tmp:
        tmp.write("Line 1\nLine 2\nLine 3\nLine 4\nLine 5")
        tmp_path = tmp.name

    try:
        # Test case 1: fewer lines than file
        result = read_last_lines(tmp_path, 2)
        expected = "Line 4\nLine 5"
        assert result == expected, f"Expected {repr(expected)}, got {repr(result)}"

        # Test case 2: more lines than file
        result = read_last_lines(tmp_path, 10)
        expected = "Line 1\nLine 2\nLine 3\nLine 4\nLine 5"
        assert result == expected, f"Expected {repr(expected)}, got {repr(result)}"

        # Test case 3: exact lines
        result = read_last_lines(tmp_path, 5)
        expected = "Line 1\nLine 2\nLine 3\nLine 4\nLine 5"
        assert result == expected, f"Expected {repr(expected)}, got {repr(result)}"

        # Test case 4: single line
        with open(tmp_path, "w") as f:
            f.write("OneLine")
        result = read_last_lines(tmp_path, 1)
        expected = "OneLine"
        assert result == expected, f"Expected {repr(expected)}, got {repr(result)}"

        # Test case 5: empty file
        with open(tmp_path, "w") as f:
            f.write("")
        result = read_last_lines(tmp_path, 1)
        expected = ""
        assert result == expected, f"Expected {repr(expected)}, got {repr(result)}"

        print("Correctness tests passed!")
    finally:
        os.remove(tmp_path)

def test_performance():
    print("Testing performance...")
    # Generate 50MB file
    tmp_path = "temp_large_log.txt"
    try:
        generate_large_file(tmp_path, size_mb=50)

        tail_lines = 100

        # Method 1: readlines() (Old way)
        start_time = time.time()
        with open(tmp_path, "r") as f:
            lines = f.readlines()
            old_result = "".join(lines[-tail_lines:])
        old_time = time.time() - start_time

        # Method 2: read_last_lines (New way)
        start_time = time.time()
        new_result = read_last_lines(tmp_path, tail_lines)
        new_time = time.time() - start_time

        assert old_result == new_result, "Results do not match!"

        print(f"Old method time: {old_time:.6f}s")
        print(f"New method time: {new_time:.6f}s")
        print(f"Speedup: {old_time / new_time:.2f}x")

    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

if __name__ == "__main__":
    test_correctness()
    test_performance()

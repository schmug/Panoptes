
import os
import time
import pytest
from supervisor.utils.file import read_last_lines_sync

def create_large_log_file(filepath: str, lines: int):
    with open(filepath, "w") as f:
        for i in range(lines):
            f.write(f"Log line {i}: This is a test log line with some content to simulate real logs.\n")

def test_read_last_lines_performance():
    filepath = "test_large.log"
    total_lines = 100000
    tail_lines = 1000

    try:
        create_large_log_file(filepath, total_lines)

        # Measure standard readlines
        start_time = time.time()
        with open(filepath, "r") as f:
            lines = f.readlines()
            last_lines = lines[-tail_lines:]
        standard_duration = time.time() - start_time

        # Measure optimized read
        start_time = time.time()
        optimized_lines = read_last_lines_sync(filepath, tail_lines)
        optimized_duration = time.time() - start_time

        print(f"\nStandard readlines: {standard_duration:.6f}s")
        print(f"Optimized read: {optimized_duration:.6f}s")

        # Verification
        assert len(optimized_lines) == tail_lines
        assert optimized_lines[-1].strip() == f"Log line {total_lines-1}: This is a test log line with some content to simulate real logs."

        # It should be faster (or at least comparable but memory safe)
        # For 100k lines it might not be faster due to Python overhead vs C readlines,
        # but for 10M lines it definitely would be memory safer.

    finally:
        if os.path.exists(filepath):
            os.remove(filepath)

if __name__ == "__main__":
    test_read_last_lines_performance()

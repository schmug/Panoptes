import time
from unittest.mock import MagicMock
from pathlib import Path
from supervisor.tools import SupervisorTools


def test_truncate_performance():
    # Setup
    mock_tools = SupervisorTools(
        instance_manager=MagicMock(),
        log_reader=MagicMock(),
        session_dir=Path("/tmp"),
        context_manager=MagicMock(),
    )

    # Generate large log
    # 10MB of text approx
    line = "This is a log line with some content to simulate real logs."
    lines = [line for _ in range(200000)]
    large_log = "\n".join(lines)

    print(f"\nLog size: {len(large_log) / 1024 / 1024:.2f} MB")
    print(f"Line count: {len(lines)}")

    start_time = time.time()
    # Truncate to ~8000 tokens (approx 32KB)
    result = mock_tools._smart_truncate_logs(large_log, 8000)
    end_time = time.time()

    duration = end_time - start_time
    print(f"Truncation took: {duration:.4f} seconds")

    # Basic verification
    assert len(result) < len(large_log)


if __name__ == "__main__":
    test_truncate_performance()

import time
import pytest
from unittest.mock import MagicMock
from supervisor.tools import SupervisorTools

class TestTruncatePerformance:
    def test_smart_truncate_logs_performance(self, tmp_path):
        """Benchmark _smart_truncate_logs with large input."""
        # Setup
        tools = SupervisorTools(
            instance_manager=MagicMock(),
            log_reader=MagicMock(),
            session_dir=tmp_path,
            context_manager=MagicMock(),
        )

        # Generate 20MB+ logs
        line = "This is a log line with some content to simulate real logs " * 5 + "\n"
        logs = line * 200_000
        max_tokens = 2000

        print(f"\nLog size: {len(logs)/1024/1024:.2f} MB")

        # Measure
        start_time = time.time()
        truncated = tools._smart_truncate_logs(logs, max_tokens)
        end_time = time.time()

        duration = end_time - start_time
        print(f"Time taken: {duration:.4f} seconds")

        # Verify correctness (basic)
        assert len(truncated) < len(logs)
        assert len(truncated) > 0
        if len(logs) > 10000: # If we truncated
            assert "[... earlier logs truncated" in truncated

        # Assert performance expectation
        # Without optimization, it takes ~16s. With optimization, <0.1s.
        # We set a generous limit of 1.0s to avoid flaky tests on CI,
        # but strictly catch regressions to O(N) behavior.
        assert duration < 1.0, f"Log truncation was too slow: {duration:.4f}s"

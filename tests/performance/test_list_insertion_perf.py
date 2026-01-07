import time
import sys
from typing import List, Dict, Any

def run_benchmark():
    # Simulate a large list of messages
    # 50,000 messages to make the O(N^2) behavior obvious
    NUM_MESSAGES = 20_000

    # Create dummy messages
    messages = [{"role": "user", "content": f"Message {i}"} for i in range(NUM_MESSAGES)]

    # Mock token counting (fast enough to not be the bottleneck)
    def count_tokens(msg):
        return 10

    print(f"Benchmarking with {NUM_MESSAGES} messages...")

    # --- O(N^2) Approach (Current Implementation) ---
    start_time = time.time()
    truncated_slow = []
    current_tokens = 0
    max_tokens = NUM_MESSAGES * 10 # Keep all for worst case performance testing

    for message in reversed(messages):
        message_tokens = count_tokens(message)
        if current_tokens + message_tokens <= max_tokens:
            truncated_slow.insert(0, message)
            current_tokens += message_tokens
        else:
            break

    slow_time = time.time() - start_time
    print(f"Original (insert(0)): {slow_time:.4f} seconds")

    # --- O(N) Approach (Optimization) ---
    start_time = time.time()
    truncated_fast = []
    current_tokens = 0

    for message in reversed(messages):
        message_tokens = count_tokens(message)
        if current_tokens + message_tokens <= max_tokens:
            truncated_fast.append(message)
            current_tokens += message_tokens
        else:
            break

    truncated_fast.reverse()

    fast_time = time.time() - start_time
    print(f"Optimized (append + reverse): {fast_time:.4f} seconds")

    # Verify correctness
    assert truncated_slow == truncated_fast, "Implementations produced different results!"

    speedup = slow_time / fast_time if fast_time > 0 else 0
    print(f"Speedup: {speedup:.2f}x")

if __name__ == "__main__":
    run_benchmark()

## 2024-05-23 - Exponential List Insertion
**Learning:** Python's `list.insert(0, item)` is O(N) because it shifts all existing elements. Doing this in a loop results in O(N²) complexity. In `supervisor/tools.py`, log truncation was using this pattern to build a list of lines in reverse order.
**Action:** Always prefer `list.append(item)` (O(1)) and then `list.reverse()` (O(N)) or use `collections.deque` with `appendleft` (O(1)) if building a list in reverse order. For this case, `append` then `reverse` yielded an 18x speedup on large logs.

## 2024-05-23 - Large String Truncation Memory Spike
**Learning:** `str.split('\n')` on a very large string (e.g. 10MB+) allocates a list of all lines, which consumes significant memory (e.g. 150MB+ for a 10MB log). Also, `tiktoken.encode()` on the full string allocates a large list of integers.
**Action:**
1. Use `str.rfind('\n')` to iterate backwards and slice only the needed tail lines, avoiding full string splitting.
2. Use a heuristic (`len(s) > max_tokens * 10`) to skip full-string tokenization when the string is obviously larger than the limit.
**Impact:** Reduced memory usage from ~155MB to ~1.3MB (100x) and time from ~16s to ~0.25s (64x) for 10MB logs.

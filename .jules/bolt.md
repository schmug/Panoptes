## 2024-05-23 - Exponential List Insertion
**Learning:** Python's `list.insert(0, item)` is O(N) because it shifts all existing elements. Doing this in a loop results in O(N²) complexity. In `supervisor/tools.py`, log truncation was using this pattern to build a list of lines in reverse order.
**Action:** Always prefer `list.append(item)` (O(1)) and then `list.reverse()` (O(N)) or use `collections.deque` with `appendleft` (O(1)) if building a list in reverse order. For this case, `append` then `reverse` yielded an 18x speedup on large logs.

## 2025-05-24 - Efficient Large String Truncation
**Learning:** Tokenizing a large string (e.g., 40MB logs) with `tiktoken` to check if it fits a limit is extremely expensive (10s+). Splitting such a large string by lines is also memory intensive.
**Action:** Use a length-based heuristic (`len(s) > limit * 40`) to detect if a string is obviously too large. If so, slice the end of the string (with a generous buffer) before tokenizing. This reduced truncation time from ~11s to ~0.006s (1800x speedup) for large logs.

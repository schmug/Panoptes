## 2024-05-23 - Exponential List Insertion
**Learning:** Python's `list.insert(0, item)` is O(N) because it shifts all existing elements. Doing this in a loop results in O(N²) complexity. In `supervisor/tools.py`, log truncation was using this pattern to build a list of lines in reverse order.
**Action:** Always prefer `list.append(item)` (O(1)) and then `list.reverse()` (O(N)) or use `collections.deque` with `appendleft` (O(1)) if building a list in reverse order. For this case, `append` then `reverse` yielded an 18x speedup on large logs.

## 2024-05-24 - Pre-slicing Large Logs
**Learning:** Log truncation functions often perform O(N) operations (splitting lines, token counting) on the entire string even when only the tail is needed. For massive logs (e.g. 50MB), this creates significant latency (e.g. 16s vs <0.1s).
**Action:** When truncating large strings to a token limit, use a conservative character-to-token ratio (e.g. 20 chars/token) to pre-slice the string to a safe length *before* performing expensive operations like splitting lines or full token counting.

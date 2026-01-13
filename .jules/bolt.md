## 2024-05-23 - Exponential List Insertion
**Learning:** Python's `list.insert(0, item)` is O(N) because it shifts all existing elements. Doing this in a loop results in O(N²) complexity. In `supervisor/tools.py`, log truncation was using this pattern to build a list of lines in reverse order.
**Action:** Always prefer `list.append(item)` (O(1)) and then `list.reverse()` (O(N)) or use `collections.deque` with `appendleft` (O(1)) if building a list in reverse order. For this case, `append` then `reverse` yielded an 18x speedup on large logs.

## 2024-05-24 - Pre-slicing for Log Truncation
**Learning:** When truncating large logs to a token limit, splitting the full string `lines = logs.split("\n")` and encoding the full string `count_tokens(logs)` is O(N) and very slow for large files (e.g. 3MB+).
**Action:** Use a conservative length-based heuristic (e.g. `estimated_chars = max_tokens * 10`) to slice the tail of the string *before* splitting or tokenizing. This reduces the problem to O(M) where M is the small truncated size, yielding massive speedups (e.g. 130x).

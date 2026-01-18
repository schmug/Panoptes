## 2024-05-23 - Exponential List Insertion
**Learning:** Python's `list.insert(0, item)` is O(N) because it shifts all existing elements. Doing this in a loop results in O(N²) complexity. In `supervisor/tools.py`, log truncation was using this pattern to build a list of lines in reverse order.
**Action:** Always prefer `list.append(item)` (O(1)) and then `list.reverse()` (O(N)) or use `collections.deque` with `appendleft` (O(1)) if building a list in reverse order. For this case, `append` then `reverse` yielded an 18x speedup on large logs.

## 2026-01-18 - Log Truncation Performance
**Learning:** `split('\n')` on large strings (10MB+) is extremely expensive (O(N) memory allocation) even if we iterate in reverse. Token counting on the full string is also O(N).
**Action:** When truncating large logs, always use a heuristic (e.g., character count) to slice the tail *before* splitting or tokenizing. This provided a 139x speedup.

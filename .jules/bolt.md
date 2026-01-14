## 2024-05-23 - Exponential List Insertion
**Learning:** Python's `list.insert(0, item)` is O(N) because it shifts all existing elements. Doing this in a loop results in O(N²) complexity. In `supervisor/tools.py`, log truncation was using this pattern to build a list of lines in reverse order.
**Action:** Always prefer `list.append(item)` (O(1)) and then `list.reverse()` (O(N)) or use `collections.deque` with `appendleft` (O(1)) if building a list in reverse order. For this case, `append` then `reverse` yielded an 18x speedup on large logs.

## 2026-01-14 - Reverse File Reading for Log Tails
**Learning:** When retrieving the "tail" of a dataset spread across multiple files (like conversation logs), reading all files in chronological order and then slicing the end is O(Total Size). Reading files in reverse order and stopping once the quota is met is O(Tail Size).
**Action:** When implementing `tail` functionality over multiple files, always sort files in reverse and accumulate results until the limit is reached. This yielded a ~47x speedup (0.71s -> 0.015s) for retrieving the last 10 lines from 900 files.

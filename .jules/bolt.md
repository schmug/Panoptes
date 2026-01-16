## 2024-05-23 - Exponential List Insertion
**Learning:** Python's `list.insert(0, item)` is O(N) because it shifts all existing elements. Doing this in a loop results in O(N²) complexity. In `supervisor/tools.py`, log truncation was using this pattern to build a list of lines in reverse order.
**Action:** Always prefer `list.append(item)` (O(1)) and then `list.reverse()` (O(N)) or use `collections.deque` with `appendleft` (O(1)) if building a list in reverse order. For this case, `append` then `reverse` yielded an 18x speedup on large logs.

## 2024-10-24 - Log Reader Tail Optimization
**Learning:** Loading full conversation history into a single string to slice the tail is inefficient (O(N) memory/time). For 50MB logs, this took ~0.9s.
**Action:** Iterate backwards through structured messages, formatting and accumulating lines until the tail limit is reached. This reduced read time to ~0.24s (3.7x speedup).

## 2024-05-23 - Exponential List Insertion
**Learning:** Python's `list.insert(0, item)` is O(N) because it shifts all existing elements. Doing this in a loop results in O(N²) complexity. In `supervisor/tools.py`, log truncation was using this pattern to build a list of lines in reverse order.
**Action:** Always prefer `list.append(item)` (O(1)) and then `list.reverse()` (O(N)) or use `collections.deque` with `appendleft` (O(1)) if building a list in reverse order. For this case, `append` then `reverse` yielded an 18x speedup on large logs.

## 2025-05-24 - React Log Streaming O(N^2)
**Learning:** Concatenating strings in React state (`prev + newChunk`) and then splitting the entire string on every render (`logs.split('\n')`) is O(N) per update, leading to O(N^2) complexity over the session. For streaming logs, this causes UI freezes as logs grow.
**Action:** Use incremental parsing. Store parsed objects in an array and a small `pendingBuffer` string. On new data, only split/parse the buffer + new chunk, then append to the array. This reduces update complexity to O(ChunkSize) and total processing to O(N). Benchmarks showed ~16x speedup (400ms -> 25ms) for 1000 lines.

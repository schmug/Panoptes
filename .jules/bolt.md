## 2024-05-23 - Exponential List Insertion
**Learning:** Python's `list.insert(0, item)` is O(N) because it shifts all existing elements. Doing this in a loop results in O(N²) complexity. In `supervisor/tools.py`, log truncation was using this pattern to build a list of lines in reverse order.
**Action:** Always prefer `list.append(item)` (O(1)) and then `list.reverse()` (O(N)) or use `collections.deque` with `appendleft` (O(1)) if building a list in reverse order. For this case, `append` then `reverse` yielded an 18x speedup on large logs.

## 2024-05-24 - React Polling Infinite Loop
**Learning:** In `LogPanel.jsx`, the polling `useEffect` depended on `fetchLogs`, which depended on `offset` (state). When `fetchLogs` updated `offset`, it recreated `fetchLogs`, re-triggering the effect and causing immediate re-fetches in a tight loop instead of the intended interval.
**Action:** Use `useRef` for values like `offset` that are used in fetching logic but don't drive rendering directly, or ensure `fetchLogs` is stable. This fixes the infinite loop and ensures the polling interval is respected.

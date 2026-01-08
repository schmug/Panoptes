## 2024-05-23 - Exponential List Insertion
**Learning:** Python's `list.insert(0, item)` is O(N) because it shifts all existing elements. Doing this in a loop results in O(N²) complexity. In `supervisor/tools.py`, log truncation was using this pattern to build a list of lines in reverse order.
**Action:** Always prefer `list.append(item)` (O(1)) and then `list.reverse()` (O(N)) or use `collections.deque` with `appendleft` (O(1)) if building a list in reverse order. For this case, `append` then `reverse` yielded an 18x speedup on large logs.

## 2024-05-23 - Reading Tail of Large Files
**Learning:** Using `readlines()` to get the last N lines of a file reads the entire file into memory, which is O(N) memory and time (where N is file size). For large log files, this is a massive bottleneck.
**Action:** Use a seek-and-read strategy from the end of the file. Implemented `read_last_lines` in `supervisor/utils.py` which reads 4KB chunks backwards until N lines are found. This yielded a >2000x speedup on a 130MB file.

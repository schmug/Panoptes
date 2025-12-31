## 2024-05-23 - [Token Counting Optimization]
**Learning:** `tiktoken` encoding is fast but becomes a bottleneck when called repeatedly on the same large conversation history in every loop iteration. The overhead is significant (O(N^2) over session lifetime).
**Action:** Use `functools.lru_cache` to cache token counts for individual message components (role, content, etc.). This reduces the complexity to O(N) over the session lifetime as only new messages are encoded.

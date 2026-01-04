## 2024-02-14 - Path Traversal in File Operations
**Vulnerability:** The `delete_session` API endpoint constructed file paths by directly concatenating user input (`session_id`) with a base directory (`./logs/supervisor_{session_id}`), allowing attackers to traverse directories using `..` and delete arbitrary files.
**Learning:** `pathlib.Path` does NOT automatically prevent path traversal when using the `/` operator or `joinpath` if the joined component contains traversal characters. It correctly models the path, which `shutil.rmtree` then acts upon.
**Prevention:** Always validate user input used in file paths. Explicitly reject traversal characters (`..`, `/`, `\`) or use `os.path.basename()` to sanitize filenames.

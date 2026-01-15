import os
from pathlib import Path

def read_last_lines_sync(file_path: Path, n: int) -> list[str]:
    """
    Synchronous version of read_last_lines_async.
    Efficiently read the last n lines of a file without loading the entire file into memory.
    Ignores a trailing newline when counting lines, to match 'tail' behavior.
    """
    if n <= 0:
        return []

    if not file_path.exists():
        return []

    file_size = os.path.getsize(file_path)
    if file_size == 0:
        return []

    lines = []
    chunk_size = 8192

    with open(file_path, "rb") as f:
        f.seek(0, 2)
        cursor = f.tell()

        buffer = b""

        # Check if file ends with newline to decide whether to skip the first empty "line"
        # Reading just the last byte
        if cursor > 0:
            f.seek(cursor - 1)
            last_char = f.read(1)
            ends_with_newline = (last_char == b'\n')
        else:
            ends_with_newline = False

        f.seek(cursor) # Restore cursor

        while (cursor > 0 or buffer) and len(lines) < n:
            if cursor > 0:
                to_read = min(chunk_size, cursor)
                cursor -= to_read
                f.seek(cursor)
                chunk = f.read(to_read)
                buffer = chunk + buffer

            # Process buffer
            while len(lines) < n:
                try:
                    newline_pos = buffer.rfind(b"\n")
                except ValueError:
                    newline_pos = -1

                if newline_pos == -1:
                    # No more newlines in buffer.
                    if cursor == 0:
                         # We are at start of file, so the rest of buffer is the first line
                         if buffer:
                             lines.append(buffer.decode("utf-8", errors="replace"))
                         buffer = b""
                    break

                # We found a newline
                line_bytes = buffer[newline_pos + 1:]

                # Logic to skip the empty line caused by trailing newline
                # This only applies to the very first line found (which is the last in file)
                # AND only if we haven't found any lines yet
                # AND only if the line is empty

                is_last_empty_segment = (len(lines) == 0 and len(line_bytes) == 0 and ends_with_newline)

                if not is_last_empty_segment:
                    lines.append(line_bytes.decode("utf-8", errors="replace"))

                buffer = buffer[:newline_pos]

    return list(reversed(lines))

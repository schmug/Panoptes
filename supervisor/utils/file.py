import os
from typing import List

def read_last_lines_sync(filepath: str, n_lines: int) -> List[str]:
    """
    Efficiently reads the last n_lines of a file without loading the entire file into memory.
    Reads backwards from the end of the file in chunks.

    Args:
        filepath: Path to the file to read.
        n_lines: Number of lines to read from the end.

    Returns:
        List of strings, where each string is a line from the file.
    """
    if n_lines <= 0:
        return []

    chunk_size = 8192

    if not os.path.exists(filepath):
        raise FileNotFoundError(f"File not found: {filepath}")

    file_size = os.path.getsize(filepath)
    if file_size == 0:
        return []

    with open(filepath, "rb") as f:
        if file_size <= chunk_size:
            # Small file, just read it all
            f.seek(0)
            content = f.read()
            lines = content.splitlines(keepends=True)
            return [l.decode('utf-8', errors='replace') for l in lines[-n_lines:]]

        # Large file, seek to end
        f.seek(0, 2)
        end_pos = f.tell()

        lines_found = 0
        block_end_pos = end_pos
        collected_lines = []

        # We need to buffer data to handle partial lines at chunk boundaries
        partial_line = b""

        while block_end_pos > 0 and lines_found < n_lines:
            seek_pos = max(0, block_end_pos - chunk_size)
            read_len = block_end_pos - seek_pos
            f.seek(seek_pos)
            chunk = f.read(read_len)

            # If we have a partial line from previous iteration (which is "later" in file),
            # append it to the end of this chunk
            if partial_line:
                chunk += partial_line
                partial_line = b""

            # Find newlines
            # We want to split, but keep ends to match readlines behavior
            # splitlines(keepends=True) works on bytes too
            chunk_lines = chunk.splitlines(keepends=True)

            if not chunk_lines:
                block_end_pos = seek_pos
                continue

            # If we are not at start of file, the first line in this chunk might be partial
            # (continuation of the line before this chunk).
            if seek_pos > 0:
                # The first element is potentially partial.
                # Save it for next iteration.
                partial_line = chunk_lines[0]
                chunk_lines = chunk_lines[1:]

            # Process lines from end of chunk to start
            for i in range(len(chunk_lines) - 1, -1, -1):
                if lines_found >= n_lines:
                    break
                collected_lines.append(chunk_lines[i])
                lines_found += 1

            block_end_pos = seek_pos

        # If we have a partial line left at the very start of file
        if partial_line and lines_found < n_lines:
             collected_lines.append(partial_line)

        # collected_lines has lines in reverse order (end of file first)
        # We need to reverse them back and decode

        result = []
        for b_line in reversed(collected_lines):
            result.append(b_line.decode('utf-8', errors='replace'))

        return result

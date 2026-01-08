"""Utility functions for the supervisor."""

import os


def read_last_lines(filepath: str, n: int, chunk_size: int = 4096) -> str:
    """
    Read the last n lines of a file without reading the entire file.

    Args:
        filepath: Path to the file to read.
        n: Number of lines to return.
        chunk_size: Size of chunks to read from the end of the file.

    Returns:
        The last n lines of the file as a string.
    """
    if n <= 0:
        return ""

    if not os.path.exists(filepath):
        return ""

    with open(filepath, "rb") as f:
        f.seek(0, 2)
        file_size = f.tell()

        if file_size == 0:
            return ""

        # We need to find n+1 newlines to ensure we have the start of the Nth line
        # But if the file ends with a newline, the last line content is between the 2nd to last and last newline.
        # Let's just find enough newlines to cover N lines.
        # If file ends with \n, we need N newlines before the last one.
        # If file doesn't end with \n, we need N newlines.

        # Strategy: Read blocks until we have at least N lines.
        # Then decode and split and take the last N.

        blocks = []
        pointer = file_size
        lines_found = 0

        # Helper to check if we have enough data
        # We need to find n lines.
        # The number of lines in a block is count('\n').
        # If the last char is \n, it counts as a line ending.
        # If we just want N lines, we essentially need to find the Nth newline from the end
        # (ignoring the very last byte if it is newline? No, splitlines handles that).

        while pointer > 0 and lines_found < n + 1: # Read a bit extra to be safe
            to_read = min(chunk_size, pointer)
            pointer -= to_read
            f.seek(pointer)
            block = f.read(to_read)

            lines_found += block.count(b"\n")
            blocks.append(block)

        text = b"".join(reversed(blocks)).decode("utf-8", errors="replace")
        lines = text.splitlines(keepends=True)

        return "".join(lines[-n:])

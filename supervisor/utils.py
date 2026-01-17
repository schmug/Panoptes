import os
import aiofiles
from pathlib import Path

async def read_file_tail(filepath: Path, n_lines: int = 100, chunk_size: int = 8192) -> str:
    """
    Efficiently read the last n_lines of a file without loading the entire file into memory.

    Args:
        filepath: Path to the file
        n_lines: Number of lines to read from the end
        chunk_size: Size of chunks to read in bytes

    Returns:
        The last n_lines of the file as a string
    """
    if not os.path.exists(filepath):
        return ""

    if n_lines <= 0:
        return ""

    async with aiofiles.open(filepath, "rb") as f:
        # Go to the end of the file
        await f.seek(0, 2)
        file_size = await f.tell()

        if file_size == 0:
            return ""

        # Check if ends with newline to determine how many newlines to find
        # If file ends with \n, we strictly need n_lines + 1 newlines to include n_lines of content
        # (because the last \n is just the terminator of the last line)
        # e.g. A\nB\n (2 lines). To get 1 line (B\n), we need to skip the last \n and find the one before B.
        # That means finding 2 \n total.

        await f.seek(file_size - 1)
        last_byte = await f.read(1)
        lines_needed = n_lines + 1 if last_byte == b'\n' else n_lines

        position = file_size
        lines_seen = 0

        while position > 0:
            read_len = min(chunk_size, position)
            position -= read_len
            await f.seek(position)
            chunk = await f.read(read_len)

            # Iterate backwards through the chunk
            # We use rfind logic manually or just iterate
            # Since chunk_size is small (8KB), iteration is fine

            for i in range(len(chunk) - 1, -1, -1):
                if chunk[i] == 10:  # \n is 10
                    lines_seen += 1
                    if lines_seen == lines_needed:
                        # Found the boundary. The content starts after this newline.
                        start_pos = position + i + 1
                        await f.seek(start_pos)
                        content = await f.read()
                        return content.decode('utf-8', errors='replace')

        # If we reached the start of the file without finding enough lines
        await f.seek(0)
        content = await f.read()
        return content.decode('utf-8', errors='replace')

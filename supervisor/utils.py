from pathlib import Path
from typing import Union

import aiofiles


async def read_file_tail(
    filepath: Union[str, Path], tail_lines: int = 100, chunk_size: int = 8192
) -> str:
    """
    Efficiently reads the last N lines of a file without loading the entire file into memory.

    Args:
        filepath: Path to the file to read.
        tail_lines: Number of lines to return from the end of the file.
        chunk_size: Size of chunks to read in bytes (default 8KB).

    Returns:
        The last `tail_lines` lines of the file as a single string.
    """
    filepath = Path(filepath)
    if not filepath.exists():
        raise FileNotFoundError(f"File not found: {filepath}")

    async with aiofiles.open(filepath, "rb") as f:
        # Go to end
        await f.seek(0, 2)
        file_size = await f.tell()

        if file_size == 0:
            return ""

        remaining_lines = tail_lines + 1  # Read an extra line to ensure we have full lines
        blocks = []

        # Start from end
        pointer = file_size

        while pointer > 0 and remaining_lines > 0:
            # Calculate where to seek to
            read_size = min(chunk_size, pointer)
            pointer -= read_size

            await f.seek(pointer)
            chunk = await f.read(read_size)

            blocks.append(chunk)
            remaining_lines -= chunk.count(b"\n")

        # Join blocks and decode
        # blocks are [last_chunk, second_last_chunk, ...]
        # We want to join them in reverse order: [..., second_last_chunk, last_chunk]
        content = b"".join(reversed(blocks))

        text = content.decode("utf-8", errors="replace")

        lines = text.splitlines(keepends=True)
        return "".join(lines[-tail_lines:])

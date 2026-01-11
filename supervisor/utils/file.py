import os

def read_last_lines(file_path: str, limit: int) -> str:
    """
    Reads the last `limit` lines from a file efficiently using backward seeking.
    Returns the content as a single string.

    This avoids reading the entire file into memory for large log files,
    changing complexity from O(File Size) to O(Result Size).
    """
    if limit <= 0:
        return ""

    BLOCK_SIZE = 8192  # 8KB chunks

    # Open in binary mode to allow seeking from end
    try:
        with open(file_path, "rb") as f:
            f.seek(0, os.SEEK_END)
            file_size = f.tell()

            if file_size == 0:
                return ""

            pos = file_size
            lines_found = 0

            # If the file ends with a newline, we don't count it as a line separator
            # for the last line. But count(b'\n') will count it.
            # "a\nb\n" -> 2 newlines. 2 lines.
            # "a\nb" -> 1 newline. 2 lines.

            while pos > 0 and lines_found <= limit:
                read_size = min(BLOCK_SIZE, pos)
                pos -= read_size
                f.seek(pos)
                block = f.read(read_size)

                # Count newlines in this block
                lines_found += block.count(b'\n')

                # If we found enough lines, stop scanning
                # We need N newlines to guarantee N+1 lines (or N if ends with \n)
                if lines_found > limit:
                    break

            # Now we need to find the exact start of the content we want.
            # pos is currently at the start of the block where we exceeded the limit (or 0).

            # Read from pos to end
            f.seek(pos)
            content = f.read()

            # Decode with error replacement to handle split multi-byte characters
            text = content.decode("utf-8", errors="replace")

            # Split lines and take the last `limit`
            # We use splitlines(keepends=True) to preserve formatting
            lines = text.splitlines(keepends=True)

            # If we have more lines than needed, take the last `limit`
            if len(lines) > limit:
                return "".join(lines[-limit:])
            else:
                return "".join(lines)

    except FileNotFoundError:
        return ""

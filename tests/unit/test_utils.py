import pytest
import os
from pathlib import Path
from supervisor.utils import read_file_tail

@pytest.mark.asyncio
async def test_read_file_tail_empty(tmp_path):
    f = tmp_path / "empty.txt"
    f.touch()
    content = await read_file_tail(f, 10)
    assert content == ""

@pytest.mark.asyncio
async def test_read_file_tail_zero_lines(tmp_path):
    f = tmp_path / "test.txt"
    f.write_text("hello\nworld")
    content = await read_file_tail(f, 0)
    assert content == ""

@pytest.mark.asyncio
async def test_read_file_tail_small_no_newline(tmp_path):
    f = tmp_path / "test.txt"
    # A\nB (2 lines)
    f.write_text("A\nB")

    # Tail 1 -> B
    content = await read_file_tail(f, 1)
    assert content == "B"

    # Tail 2 -> A\nB
    content = await read_file_tail(f, 2)
    assert content == "A\nB"

@pytest.mark.asyncio
async def test_read_file_tail_small_with_newline(tmp_path):
    f = tmp_path / "test.txt"
    # A\nB\n (2 lines)
    f.write_text("A\nB\n")

    # Tail 1 -> B\n
    content = await read_file_tail(f, 1)
    assert content == "B\n"

    # Tail 2 -> A\nB\n
    content = await read_file_tail(f, 2)
    assert content == "A\nB\n"

@pytest.mark.asyncio
async def test_read_file_tail_more_lines_than_file(tmp_path):
    f = tmp_path / "test.txt"
    f.write_text("A\nB\n")
    content = await read_file_tail(f, 10)
    assert content == "A\nB\n"

@pytest.mark.asyncio
async def test_read_file_tail_exact_lines(tmp_path):
    f = tmp_path / "test.txt"
    f.write_text("A\nB\n")
    content = await read_file_tail(f, 2)
    assert content == "A\nB\n"

@pytest.mark.asyncio
async def test_read_file_tail_unicode(tmp_path):
    f = tmp_path / "test.txt"
    # 3 lines
    text = "Hello\n👋 World\nEnd"
    f.write_text(text, encoding="utf-8")

    content = await read_file_tail(f, 2)
    assert content == "👋 World\nEnd"

@pytest.mark.asyncio
async def test_read_file_tail_large_chunks(tmp_path):
    # Create file larger than chunk size (default 8192)
    # We force chunk_size=100 for this test to ensure multiple chunks are read
    f = tmp_path / "large.txt"
    line = "x" * 50
    # 20 lines => ~1KB. Chunk 100 bytes => ~10 chunks.
    full_content = "\n".join([f"{i}:{line}" for i in range(20)])
    f.write_text(full_content)

    # Get last 5 lines
    # Last line is 19. Start from 15.
    expected = "\n".join([f"{i}:{line}" for i in range(15, 20)])

    content = await read_file_tail(f, 5, chunk_size=100)
    assert content == expected

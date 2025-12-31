"""
Unit tests for the ContextManager class.

These tests verify token counting, summarization triggers,
tool message validation, and context statistics.
"""

import pytest
from unittest.mock import patch, MagicMock

from supervisor.context_manager import ContextManager


class TestContextManagerInit:
    """Tests for ContextManager initialization."""

    @patch("supervisor.context_manager.AsyncOpenAI")
    def test_default_initialization(self, mock_openai):
        """Test default initialization values."""
        manager = ContextManager(api_key="test-key")
        assert manager.max_tokens == 200_000
        assert manager.buffer_tokens == 15_000

    @patch("supervisor.context_manager.AsyncOpenAI")
    def test_custom_token_limits(self, mock_openai):
        """Test custom token limit configuration."""
        manager = ContextManager(
            max_tokens=100_000, buffer_tokens=10_000, api_key="test-key"
        )
        assert manager.max_tokens == 100_000
        assert manager.buffer_tokens == 10_000


class TestTokenCounting:
    """Tests for token counting functionality."""

    @patch("supervisor.context_manager.AsyncOpenAI")
    def test_count_empty_messages(self, mock_openai):
        """Test token count for empty message list."""
        manager = ContextManager(api_key="test-key")
        assert manager.count_tokens([]) == 0

    @patch("supervisor.context_manager.AsyncOpenAI")
    def test_count_simple_message(self, mock_openai):
        """Test token count for a simple message."""
        manager = ContextManager(api_key="test-key")
        messages = [{"role": "user", "content": "Hello world"}]
        count = manager.count_tokens(messages)
        assert count > 0  # Should have some tokens

    @patch("supervisor.context_manager.AsyncOpenAI")
    def test_count_multiple_messages(self, mock_openai):
        """Test token count increases with more messages."""
        manager = ContextManager(api_key="test-key")
        one_message = [{"role": "user", "content": "Hello"}]
        two_messages = [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi there!"},
        ]
        assert manager.count_tokens(two_messages) > manager.count_tokens(one_message)

    @patch("supervisor.context_manager.AsyncOpenAI")
    def test_count_message_with_tool_calls(self, mock_openai):
        """Test token count for message with tool calls."""
        manager = ContextManager(api_key="test-key")
        messages = [
            {
                "role": "assistant",
                "content": "I'll help you.",
                "tool_calls": [
                    {
                        "id": "call_123",
                        "function": {
                            "name": "spawn_codex_instance",
                            "arguments": '{"specialist": "web"}',
                        },
                    }
                ],
            }
        ]
        count = manager.count_tokens(messages)
        assert count > 0

    @patch("supervisor.context_manager.AsyncOpenAI")
    def test_count_tool_response_message(self, mock_openai):
        """Test token count for tool response message."""
        manager = ContextManager(api_key="test-key")
        messages = [
            {
                "role": "tool",
                "tool_call_id": "call_123",
                "content": "Instance spawned successfully",
            }
        ]
        count = manager.count_tokens(messages)
        assert count > 0


class TestShouldSummarize:
    """Tests for summarization trigger detection."""

    @patch("supervisor.context_manager.AsyncOpenAI")
    def test_should_not_summarize_small_context(self, mock_openai):
        """Test that small context doesn't trigger summarization."""
        manager = ContextManager(
            max_tokens=1000, buffer_tokens=100, api_key="test-key"
        )
        messages = [{"role": "user", "content": "Short message"}]
        assert manager.should_summarize(messages) is False

    @patch("supervisor.context_manager.AsyncOpenAI")
    def test_should_summarize_at_threshold(self, mock_openai):
        """Test that threshold triggers summarization."""
        manager = ContextManager(
            max_tokens=100, buffer_tokens=10, api_key="test-key"
        )
        # Create a message that exceeds threshold (90 tokens)
        long_content = "word " * 100  # This should exceed 90 tokens
        messages = [{"role": "user", "content": long_content}]
        assert manager.should_summarize(messages) is True


class TestValidateToolMessageStructure:
    """Tests for orphaned tool message validation."""

    @patch("supervisor.context_manager.AsyncOpenAI")
    def test_empty_messages(self, mock_openai):
        """Test validation of empty message list."""
        manager = ContextManager(api_key="test-key")
        result = manager._validate_tool_message_structure([])
        assert result == []

    @patch("supervisor.context_manager.AsyncOpenAI")
    def test_valid_tool_sequence(self, mock_openai):
        """Test that valid tool call sequences are preserved."""
        manager = ContextManager(api_key="test-key")
        messages = [
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [
                    {"id": "call_123", "function": {"name": "test", "arguments": "{}"}}
                ],
            },
            {"role": "tool", "tool_call_id": "call_123", "content": "result"},
        ]
        result = manager._validate_tool_message_structure(messages)
        assert len(result) == 2

    @patch("supervisor.context_manager.AsyncOpenAI")
    def test_orphaned_tool_message_removed(self, mock_openai):
        """Test that orphaned tool messages are removed."""
        manager = ContextManager(api_key="test-key")
        messages = [
            # Orphaned tool message - no preceding tool_calls
            {"role": "tool", "tool_call_id": "orphan_123", "content": "orphaned"},
            {"role": "user", "content": "Hello"},
        ]
        result = manager._validate_tool_message_structure(messages)
        assert len(result) == 1
        assert result[0]["role"] == "user"

    @patch("supervisor.context_manager.AsyncOpenAI")
    def test_mixed_valid_and_orphaned(self, mock_openai):
        """Test mixed valid and orphaned tool messages."""
        manager = ContextManager(api_key="test-key")
        messages = [
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [{"id": "valid_123", "function": {"name": "test", "arguments": "{}"}}],
            },
            {"role": "tool", "tool_call_id": "valid_123", "content": "valid result"},
            {"role": "tool", "tool_call_id": "orphan_456", "content": "orphaned"},
        ]
        result = manager._validate_tool_message_structure(messages)
        assert len(result) == 2  # assistant + valid tool, orphan removed

    @patch("supervisor.context_manager.AsyncOpenAI")
    def test_user_messages_preserved(self, mock_openai):
        """Test that user messages are always preserved."""
        manager = ContextManager(api_key="test-key")
        messages = [
            {"role": "user", "content": "Question 1"},
            {"role": "assistant", "content": "Answer 1"},
            {"role": "user", "content": "Question 2"},
        ]
        result = manager._validate_tool_message_structure(messages)
        assert len(result) == 3


class TestFormatMessagesForSummary:
    """Tests for message formatting for summarization."""

    @patch("supervisor.context_manager.AsyncOpenAI")
    def test_format_user_message(self, mock_openai):
        """Test formatting of user message."""
        manager = ContextManager(api_key="test-key")
        messages = [{"role": "user", "content": "Hello"}]
        result = manager._format_messages_for_summary(messages)
        assert "USER: Hello" in result

    @patch("supervisor.context_manager.AsyncOpenAI")
    def test_format_assistant_message(self, mock_openai):
        """Test formatting of assistant message."""
        manager = ContextManager(api_key="test-key")
        messages = [{"role": "assistant", "content": "Hi there"}]
        result = manager._format_messages_for_summary(messages)
        assert "ASSISTANT: Hi there" in result

    @patch("supervisor.context_manager.AsyncOpenAI")
    def test_format_tool_calls(self, mock_openai):
        """Test formatting of tool calls."""
        manager = ContextManager(api_key="test-key")
        messages = [
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [
                    {
                        "function": {
                            "name": "spawn_codex_instance",
                            "arguments": '{"specialist": "web"}',
                        }
                    }
                ],
            }
        ]
        result = manager._format_messages_for_summary(messages)
        assert "TOOL_CALL: spawn_codex_instance" in result

    @patch("supervisor.context_manager.AsyncOpenAI")
    def test_format_tool_result(self, mock_openai):
        """Test formatting of tool result message."""
        manager = ContextManager(api_key="test-key")
        messages = [
            {"role": "tool", "tool_call_id": "call_123", "content": "Instance started"}
        ]
        result = manager._format_messages_for_summary(messages)
        assert "TOOL_RESULT[call_123]: Instance started" in result


class TestGetContextStats:
    """Tests for context statistics."""

    @patch("supervisor.context_manager.AsyncOpenAI")
    def test_stats_structure(self, mock_openai):
        """Test that stats contain expected keys."""
        manager = ContextManager(api_key="test-key")
        messages = [{"role": "user", "content": "Hello"}]
        stats = manager.get_context_stats(messages)

        assert "total_messages" in stats
        assert "total_tokens" in stats
        assert "max_tokens" in stats
        assert "buffer_remaining" in stats
        assert "should_summarize" in stats
        assert "utilization_percent" in stats

    @patch("supervisor.context_manager.AsyncOpenAI")
    def test_stats_values(self, mock_openai):
        """Test that stats values are correct."""
        manager = ContextManager(
            max_tokens=1000, buffer_tokens=100, api_key="test-key"
        )
        messages = [{"role": "user", "content": "Hello"}]
        stats = manager.get_context_stats(messages)

        assert stats["total_messages"] == 1
        assert stats["total_tokens"] > 0
        assert stats["max_tokens"] == 1000
        assert stats["should_summarize"] is False
        assert 0 <= stats["utilization_percent"] <= 100

    @patch("supervisor.context_manager.AsyncOpenAI")
    def test_empty_messages_stats(self, mock_openai):
        """Test stats for empty message list."""
        manager = ContextManager(api_key="test-key")
        stats = manager.get_context_stats([])

        assert stats["total_messages"] == 0
        assert stats["total_tokens"] == 0
        assert stats["utilization_percent"] == 0.0

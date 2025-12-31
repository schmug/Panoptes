"""
Unit tests for the TodoGenerator class.

These tests verify TODO parsing, validation, and normalization logic.
"""

import pytest
from unittest.mock import MagicMock, AsyncMock, patch
import json


class TestTodoGeneratorInit:
    """Tests for TodoGenerator initialization."""

    @patch("supervisor.todo_generator.AsyncOpenAI")
    def test_openrouter_detection_by_key_prefix(self, mock_openai):
        """Test that OpenRouter is detected by sk-or- prefix."""
        from supervisor.todo_generator import TodoGenerator

        generator = TodoGenerator(api_key="sk-or-test-key")

        assert generator.use_openrouter is True

    @patch("supervisor.todo_generator.AsyncOpenAI")
    def test_openai_detection_by_key_prefix(self, mock_openai):
        """Test that OpenAI is detected by regular key."""
        from supervisor.todo_generator import TodoGenerator

        generator = TodoGenerator(api_key="sk-test-key")

        assert generator.use_openrouter is False

    @patch("supervisor.todo_generator.AsyncOpenAI")
    def test_explicit_provider_override(self, mock_openai):
        """Test that explicit provider overrides auto-detection."""
        from supervisor.todo_generator import TodoGenerator

        generator = TodoGenerator(api_key="sk-or-test-key", use_openrouter=False)

        assert generator.use_openrouter is False


class TestValidateAndNormalizeTodos:
    """Tests for TODO validation and normalization."""

    @patch("supervisor.todo_generator.AsyncOpenAI")
    def test_normalize_empty_list(self, mock_openai):
        """Test normalizing empty todo list."""
        from supervisor.todo_generator import TodoGenerator

        generator = TodoGenerator(api_key="test-key")

        result = generator._validate_and_normalize_todos([])

        assert result == []

    @patch("supervisor.todo_generator.AsyncOpenAI")
    def test_normalize_complete_todo(self, mock_openai):
        """Test normalizing a complete todo item."""
        from supervisor.todo_generator import TodoGenerator

        generator = TodoGenerator(api_key="test-key")

        todos = [
            {
                "id": "test-001",
                "description": "Test task",
                "priority": "high",
                "status": "pending",
                "notes": "Some notes",
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z",
                "subtasks": [],
            }
        ]

        result = generator._validate_and_normalize_todos(todos)

        assert len(result) == 1
        assert result[0]["id"] == "test-001"
        assert result[0]["description"] == "Test task"
        assert result[0]["priority"] == "high"

    @patch("supervisor.todo_generator.AsyncOpenAI")
    def test_normalize_missing_fields(self, mock_openai):
        """Test normalizing todo with missing fields."""
        from supervisor.todo_generator import TodoGenerator

        generator = TodoGenerator(api_key="test-key")

        todos = [{"description": "Only description"}]

        result = generator._validate_and_normalize_todos(todos)

        assert len(result) == 1
        assert "id" in result[0]
        assert result[0]["description"] == "Only description"
        assert result[0]["priority"] == "medium"  # default
        assert result[0]["status"] == "pending"  # default
        assert result[0]["notes"] == ""  # default
        assert "created_at" in result[0]
        assert "updated_at" in result[0]
        assert result[0]["subtasks"] == []

    @patch("supervisor.todo_generator.AsyncOpenAI")
    def test_normalize_invalid_priority(self, mock_openai):
        """Test that invalid priority is normalized to medium."""
        from supervisor.todo_generator import TodoGenerator

        generator = TodoGenerator(api_key="test-key")

        todos = [{"description": "Test", "priority": "invalid"}]

        result = generator._validate_and_normalize_todos(todos)

        assert result[0]["priority"] == "medium"

    @patch("supervisor.todo_generator.AsyncOpenAI")
    def test_normalize_valid_priorities(self, mock_openai):
        """Test that valid priorities are preserved."""
        from supervisor.todo_generator import TodoGenerator

        generator = TodoGenerator(api_key="test-key")

        for priority in ["high", "medium", "low"]:
            todos = [{"description": "Test", "priority": priority}]
            result = generator._validate_and_normalize_todos(todos)
            assert result[0]["priority"] == priority

    @patch("supervisor.todo_generator.AsyncOpenAI")
    def test_normalize_invalid_status(self, mock_openai):
        """Test that invalid status is normalized to pending."""
        from supervisor.todo_generator import TodoGenerator

        generator = TodoGenerator(api_key="test-key")

        todos = [{"description": "Test", "status": "invalid"}]

        result = generator._validate_and_normalize_todos(todos)

        assert result[0]["status"] == "pending"

    @patch("supervisor.todo_generator.AsyncOpenAI")
    def test_normalize_completed_status(self, mock_openai):
        """Test that completed status is preserved."""
        from supervisor.todo_generator import TodoGenerator

        generator = TodoGenerator(api_key="test-key")

        todos = [{"description": "Test", "status": "completed"}]

        result = generator._validate_and_normalize_todos(todos)

        assert result[0]["status"] == "completed"

    @patch("supervisor.todo_generator.AsyncOpenAI")
    def test_normalize_nested_subtasks(self, mock_openai):
        """Test normalizing nested subtasks."""
        from supervisor.todo_generator import TodoGenerator

        generator = TodoGenerator(api_key="test-key")

        todos = [
            {
                "description": "Parent",
                "subtasks": [
                    {
                        "description": "Child 1",
                        "subtasks": [{"description": "Grandchild"}],
                    },
                    {"description": "Child 2"},
                ],
            }
        ]

        result = generator._validate_and_normalize_todos(todos)

        assert len(result) == 1
        assert len(result[0]["subtasks"]) == 2
        assert len(result[0]["subtasks"][0]["subtasks"]) == 1
        assert result[0]["subtasks"][0]["subtasks"][0]["description"] == "Grandchild"

    @patch("supervisor.todo_generator.AsyncOpenAI")
    def test_id_generation_for_missing_ids(self, mock_openai):
        """Test that IDs are auto-generated for todos without IDs."""
        from supervisor.todo_generator import TodoGenerator

        generator = TodoGenerator(api_key="test-key")

        todos = [
            {"description": "First"},
            {"description": "Second"},
            {"description": "Third"},
        ]

        result = generator._validate_and_normalize_todos(todos)

        # All should have unique IDs
        ids = [t["id"] for t in result]
        assert len(set(ids)) == 3

    @patch("supervisor.todo_generator.AsyncOpenAI")
    def test_preserve_existing_timestamps(self, mock_openai):
        """Test that existing timestamps are preserved."""
        from supervisor.todo_generator import TodoGenerator

        generator = TodoGenerator(api_key="test-key")

        original_time = "2024-06-15T12:00:00Z"
        todos = [
            {
                "description": "Test",
                "created_at": original_time,
                "updated_at": original_time,
            }
        ]

        result = generator._validate_and_normalize_todos(todos)

        assert result[0]["created_at"] == original_time
        assert result[0]["updated_at"] == original_time


class TestGenerateTodosFromConfig:
    """Tests for TODO generation from config."""

    @pytest.mark.asyncio
    @patch("supervisor.todo_generator.AsyncOpenAI")
    async def test_parse_json_response(self, mock_openai):
        """Test parsing clean JSON response."""
        from supervisor.todo_generator import TodoGenerator

        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = json.dumps(
            [{"id": "test-1", "description": "Test task", "priority": "high"}]
        )

        mock_client = MagicMock()
        mock_client.chat.completions.create = AsyncMock(return_value=mock_response)
        mock_openai.return_value = mock_client

        generator = TodoGenerator(api_key="test-key")
        result = await generator.generate_todos_from_config("test config")

        assert len(result) == 1
        assert result[0]["description"] == "Test task"

    @pytest.mark.asyncio
    @patch("supervisor.todo_generator.AsyncOpenAI")
    async def test_parse_json_in_code_block(self, mock_openai):
        """Test parsing JSON wrapped in markdown code block."""
        from supervisor.todo_generator import TodoGenerator

        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[
            0
        ].message.content = (
            '```json\n[{"id": "test-1", "description": "Test task"}]\n```'
        )

        mock_client = MagicMock()
        mock_client.chat.completions.create = AsyncMock(return_value=mock_response)
        mock_openai.return_value = mock_client

        generator = TodoGenerator(api_key="test-key")
        result = await generator.generate_todos_from_config("test config")

        assert len(result) == 1
        assert result[0]["description"] == "Test task"

    @pytest.mark.asyncio
    @patch("supervisor.todo_generator.AsyncOpenAI")
    async def test_api_error_raises(self, mock_openai):
        """Test that API errors are propagated."""
        from supervisor.todo_generator import TodoGenerator

        mock_client = MagicMock()
        mock_client.chat.completions.create = AsyncMock(
            side_effect=Exception("API Error")
        )
        mock_openai.return_value = mock_client

        generator = TodoGenerator(api_key="test-key")

        with pytest.raises(Exception, match="API Error"):
            await generator.generate_todos_from_config("test config")

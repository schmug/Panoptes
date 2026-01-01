"""
Unit tests for the TodoGenerator class.

These tests verify TODO parsing, validation, and normalization logic.
"""

import json
from unittest.mock import MagicMock, AsyncMock, patch

import pytest


@pytest.fixture(autouse=True)
def mock_llm_client():
    client = MagicMock()

    def _factory(*args, **kwargs):
        return client, kwargs.get("use_openrouter", False)

    with patch("supervisor.todo_generator.create_llm_client", side_effect=_factory):
        yield client


class TestTodoGeneratorInit:
    """Tests for TodoGenerator initialization."""

    def test_openrouter_detection_by_key_prefix(self):
        """Test that OpenRouter is detected by sk-or- prefix."""
        from supervisor.todo_generator import TodoGenerator

        generator = TodoGenerator(api_key="sk-or-test-key")

        assert generator.use_openrouter is True

    def test_openai_detection_by_key_prefix(self):
        """Test that OpenAI is detected by regular key."""
        from supervisor.todo_generator import TodoGenerator

        generator = TodoGenerator(api_key="sk-test-key")

        assert generator.use_openrouter is False

    def test_explicit_provider_override(self):
        """Test that explicit provider overrides auto-detection."""
        from supervisor.todo_generator import TodoGenerator

        generator = TodoGenerator(api_key="sk-or-test-key", use_openrouter=False)

        assert generator.use_openrouter is False


class TestValidateAndNormalizeTodos:
    """Tests for TODO validation and normalization."""

    def test_normalize_empty_list(self):
        """Test normalizing empty todo list."""
        from supervisor.todo_generator import TodoGenerator

        generator = TodoGenerator(api_key="test-key")

        result = generator._validate_and_normalize_todos([])

        assert result == []

    def test_normalize_complete_todo(self):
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

    def test_normalize_missing_fields(self):
        """Test normalizing todo with missing fields."""
        from supervisor.todo_generator import TodoGenerator

        generator = TodoGenerator(api_key="test-key")

        todos = [{"description": "Only description"}]

        result = generator._validate_and_normalize_todos(todos)

        assert len(result) == 1
        assert "id" in result[0]
        assert result[0]["description"] == "Only description"
        assert result[0]["priority"] == "medium"
        assert result[0]["status"] == "pending"
        assert result[0]["notes"] == ""
        assert "created_at" in result[0]
        assert "updated_at" in result[0]
        assert result[0]["subtasks"] == []

    def test_normalize_invalid_priority(self):
        """Test that invalid priority is normalized to medium."""
        from supervisor.todo_generator import TodoGenerator

        generator = TodoGenerator(api_key="test-key")

        todos = [{"description": "Test", "priority": "invalid"}]

        result = generator._validate_and_normalize_todos(todos)

        assert result[0]["priority"] == "medium"

    def test_normalize_valid_priorities(self):
        """Test that valid priorities are preserved."""
        from supervisor.todo_generator import TodoGenerator

        generator = TodoGenerator(api_key="test-key")

        for priority in ["high", "medium", "low"]:
            todos = [{"description": "Test", "priority": priority}]
            result = generator._validate_and_normalize_todos(todos)
            assert result[0]["priority"] == priority

    def test_normalize_invalid_status(self):
        """Test that invalid status is normalized to pending."""
        from supervisor.todo_generator import TodoGenerator

        generator = TodoGenerator(api_key="test-key")

        todos = [{"description": "Test", "status": "invalid"}]

        result = generator._validate_and_normalize_todos(todos)

        assert result[0]["status"] == "pending"

    def test_normalize_completed_status(self):
        """Test that completed status is preserved."""
        from supervisor.todo_generator import TodoGenerator

        generator = TodoGenerator(api_key="test-key")

        todos = [{"description": "Test", "status": "completed"}]

        result = generator._validate_and_normalize_todos(todos)

        assert result[0]["status"] == "completed"

    def test_normalize_nested_subtasks(self):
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

    def test_id_generation_for_missing_ids(self):
        """Test that IDs are auto-generated for todos without IDs."""
        from supervisor.todo_generator import TodoGenerator

        generator = TodoGenerator(api_key="test-key")

        todos = [
            {"description": "First"},
            {"description": "Second"},
            {"description": "Third"},
        ]

        result = generator._validate_and_normalize_todos(todos)

        ids = [t["id"] for t in result]
        assert len(set(ids)) == 3

    def test_preserve_existing_timestamps(self):
        """Test that existing timestamps are preserved."""
        from supervisor.todo_generator import TodoGenerator

        generator = TodoGenerator(api_key="test-key")

        todos = [
            {
                "description": "Test",
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-02T00:00:00Z",
            }
        ]

        result = generator._validate_and_normalize_todos(todos)

        assert result[0]["created_at"] == "2024-01-01T00:00:00Z"
        assert result[0]["updated_at"] == "2024-01-02T00:00:00Z"


class TestGenerateTodosFromConfig:
    """Tests for TODO generation from configuration."""

    @pytest.mark.asyncio
    async def test_parse_json_response(self, mock_llm_client):
        """Test parsing JSON response from API."""
        from supervisor.todo_generator import TodoGenerator

        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = """
        [
            {
                "id": "test-001",
                "description": "Test task",
                "priority": "high",
                "status": "pending",
                "subtasks": []
            }
        ]
        """

        mock_llm_client.chat.completions.create = AsyncMock(return_value=mock_response)

        generator = TodoGenerator(api_key="test-key")

        todos = await generator.generate_todos_from_config("test config")

        assert len(todos) == 1
        assert todos[0]["id"] == "test-001"

    @pytest.mark.asyncio
    async def test_parse_json_in_code_block(self, mock_llm_client):
        """Test parsing JSON wrapped in code block."""
        from supervisor.todo_generator import TodoGenerator

        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = """
        ```json
        [
            {
                "description": "Test task",
                "priority": "medium",
                "status": "pending",
                "subtasks": []
            }
        ]
        ```
        """

        mock_llm_client.chat.completions.create = AsyncMock(return_value=mock_response)

        generator = TodoGenerator(api_key="test-key")

        todos = await generator.generate_todos_from_config("test config")

        assert len(todos) == 1
        assert todos[0]["description"] == "Test task"

    @pytest.mark.asyncio
    async def test_api_error_raises(self, mock_llm_client):
        """Test that API errors are raised."""
        from supervisor.todo_generator import TodoGenerator

        mock_llm_client.chat.completions.create = AsyncMock(
            side_effect=Exception("API Error")
        )

        generator = TodoGenerator(api_key="test-key")

        with pytest.raises(Exception):
            await generator.generate_todos_from_config("test config")

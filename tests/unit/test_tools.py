"""
Unit tests for the SupervisorTools class.

These tests verify tool definitions, log truncation logic,
and todo list helper functions.
"""

import pytest
from unittest.mock import MagicMock, AsyncMock, patch
from pathlib import Path


class TestGetToolDefinitions:
    """Tests for tool definition structure."""

    @patch("supervisor.tools.tiktoken")
    def test_tool_definitions_structure(self, mock_tiktoken, tmp_path):
        """Test that tool definitions have correct structure."""
        from supervisor.tools import SupervisorTools

        mock_tiktoken.get_encoding.return_value = MagicMock()

        tools = SupervisorTools(
            instance_manager=MagicMock(),
            log_reader=MagicMock(),
            session_dir=tmp_path,
            context_manager=MagicMock(),
        )

        definitions = tools.get_tool_definitions()

        assert isinstance(definitions, list)
        assert len(definitions) > 0

        for tool in definitions:
            assert "type" in tool
            assert tool["type"] == "function"
            assert "function" in tool
            assert "name" in tool["function"]
            assert "description" in tool["function"]
            assert "parameters" in tool["function"]

    @patch("supervisor.tools.tiktoken")
    def test_required_tools_present(self, mock_tiktoken, tmp_path):
        """Test that all required tools are present."""
        from supervisor.tools import SupervisorTools

        mock_tiktoken.get_encoding.return_value = MagicMock()

        tools = SupervisorTools(
            instance_manager=MagicMock(),
            log_reader=MagicMock(),
            session_dir=tmp_path,
            context_manager=MagicMock(),
        )

        definitions = tools.get_tool_definitions()
        tool_names = [t["function"]["name"] for t in definitions]

        required_tools = [
            "spawn_codex",
            "terminate_instance",
            "send_followup",
            "list_instances",
            "read_instance_logs",
            "write_supervisor_note",
            "read_supervisor_notes",
            "update_supervisor_todo",
            "read_supervisor_todo",
            "read_supervisor_conversation",
            "search_supervisor_history",
            "wait_for_instance",
            "web_search",
            "finished",
        ]

        for required_tool in required_tools:
            assert required_tool in tool_names, f"Missing tool: {required_tool}"

    @patch("supervisor.tools.tiktoken")
    def test_benchmark_mode_adds_submission_tool(self, mock_tiktoken, tmp_path):
        """Test that benchmark mode adds submission handler tool."""
        from supervisor.tools import SupervisorTools

        mock_tiktoken.get_encoding.return_value = MagicMock()

        tools = SupervisorTools(
            instance_manager=MagicMock(),
            log_reader=MagicMock(),
            session_dir=tmp_path,
            context_manager=MagicMock(),
            benchmark_mode=True,
            submission_config={"type": "ctf"},
        )

        definitions = tools.get_tool_definitions()
        tool_names = [t["function"]["name"] for t in definitions]

        # Should have submit_ctf_flag for CTF mode
        assert "submit_ctf_flag" in tool_names

    @patch("supervisor.tools.tiktoken")
    def test_normal_mode_has_submit_tool(self, mock_tiktoken, tmp_path):
        """Test that normal mode has submit vulnerability tool."""
        from supervisor.tools import SupervisorTools

        mock_tiktoken.get_encoding.return_value = MagicMock()

        tools = SupervisorTools(
            instance_manager=MagicMock(),
            log_reader=MagicMock(),
            session_dir=tmp_path,
            context_manager=MagicMock(),
            benchmark_mode=False,
        )

        definitions = tools.get_tool_definitions()
        tool_names = [t["function"]["name"] for t in definitions]

        assert "submit" in tool_names


class TestSmartTruncateLogs:
    """Tests for log truncation logic."""

    @patch("supervisor.tools.tiktoken")
    def test_empty_logs_return_empty(self, mock_tiktoken, tmp_path):
        """Test that empty logs return empty."""
        from supervisor.tools import SupervisorTools

        mock_encoding = MagicMock()
        mock_encoding.encode.return_value = []
        mock_tiktoken.get_encoding.return_value = mock_encoding

        tools = SupervisorTools(
            instance_manager=MagicMock(),
            log_reader=MagicMock(),
            session_dir=tmp_path,
            context_manager=MagicMock(),
        )

        result = tools._smart_truncate_logs("", 100)
        assert result == ""

    @patch("supervisor.tools.tiktoken")
    def test_short_logs_not_truncated(self, mock_tiktoken, tmp_path):
        """Test that short logs are not truncated."""
        from supervisor.tools import SupervisorTools

        mock_encoding = MagicMock()
        # Simulate 10 tokens for any text
        mock_encoding.encode.return_value = list(range(10))
        mock_tiktoken.get_encoding.return_value = mock_encoding

        tools = SupervisorTools(
            instance_manager=MagicMock(),
            log_reader=MagicMock(),
            session_dir=tmp_path,
            context_manager=MagicMock(),
        )

        logs = "Short log message"
        result = tools._smart_truncate_logs(logs, 100)
        assert result == logs

    @patch("supervisor.tools.tiktoken")
    def test_long_logs_truncated(self, mock_tiktoken, tmp_path):
        """Test that long logs are truncated when exceeding token limit."""
        from supervisor.tools import SupervisorTools

        mock_encoding = MagicMock()
        # Return token count based on text length (1 token per 4 chars approx)
        mock_encoding.encode.side_effect = lambda text: list(range(len(text) // 4 + 1))
        mock_tiktoken.get_encoding.return_value = mock_encoding

        tools = SupervisorTools(
            instance_manager=MagicMock(),
            log_reader=MagicMock(),
            session_dir=tmp_path,
            context_manager=MagicMock(),
        )

        # Create logs that will exceed the token limit
        logs = "\n".join([f"This is a long log line number {i}" for i in range(100)])
        result = tools._smart_truncate_logs(logs, 20)  # Very low limit

        # Should contain truncation message and be shorter than original
        assert "[... earlier logs truncated" in result
        assert len(result) < len(logs)


class TestTodoHelpers:
    """Tests for todo list helper functions."""

    @patch("supervisor.tools.tiktoken")
    def test_find_todo_recursive_top_level(self, mock_tiktoken, tmp_path):
        """Test finding a top-level todo item."""
        from supervisor.tools import SupervisorTools

        mock_tiktoken.get_encoding.return_value = MagicMock()

        tools = SupervisorTools(
            instance_manager=MagicMock(),
            log_reader=MagicMock(),
            session_dir=tmp_path,
            context_manager=MagicMock(),
        )

        todos = [
            {"id": "abc123", "description": "Task 1", "subtasks": []},
            {"id": "def456", "description": "Task 2", "subtasks": []},
        ]

        item, parent_list = tools._find_todo_recursive(todos, "abc123")

        assert item is not None
        assert item["id"] == "abc123"
        assert parent_list is todos

    @patch("supervisor.tools.tiktoken")
    def test_find_todo_recursive_nested(self, mock_tiktoken, tmp_path):
        """Test finding a nested todo item."""
        from supervisor.tools import SupervisorTools

        mock_tiktoken.get_encoding.return_value = MagicMock()

        tools = SupervisorTools(
            instance_manager=MagicMock(),
            log_reader=MagicMock(),
            session_dir=tmp_path,
            context_manager=MagicMock(),
        )

        subtasks = [{"id": "sub789", "description": "Subtask", "subtasks": []}]
        todos = [
            {"id": "abc123", "description": "Task 1", "subtasks": subtasks},
        ]

        item, parent_list = tools._find_todo_recursive(todos, "sub789")

        assert item is not None
        assert item["id"] == "sub789"
        assert parent_list is subtasks

    @patch("supervisor.tools.tiktoken")
    def test_find_todo_recursive_not_found(self, mock_tiktoken, tmp_path):
        """Test finding a non-existent todo item."""
        from supervisor.tools import SupervisorTools

        mock_tiktoken.get_encoding.return_value = MagicMock()

        tools = SupervisorTools(
            instance_manager=MagicMock(),
            log_reader=MagicMock(),
            session_dir=tmp_path,
            context_manager=MagicMock(),
        )

        todos = [{"id": "abc123", "description": "Task 1", "subtasks": []}]

        item, parent_list = tools._find_todo_recursive(todos, "nonexistent")

        assert item is None
        assert parent_list is None

    @patch("supervisor.tools.tiktoken")
    def test_flatten_todos_recursive(self, mock_tiktoken, tmp_path):
        """Test flattening hierarchical todos."""
        from supervisor.tools import SupervisorTools

        mock_tiktoken.get_encoding.return_value = MagicMock()

        tools = SupervisorTools(
            instance_manager=MagicMock(),
            log_reader=MagicMock(),
            session_dir=tmp_path,
            context_manager=MagicMock(),
        )

        todos = [
            {
                "id": "1",
                "description": "Parent",
                "subtasks": [
                    {
                        "id": "1.1",
                        "description": "Child 1",
                        "subtasks": [
                            {"id": "1.1.1", "description": "Grandchild", "subtasks": []}
                        ],
                    },
                    {"id": "1.2", "description": "Child 2", "subtasks": []},
                ],
            },
        ]

        result = tools._flatten_todos_recursive(todos)

        assert len(result) == 4
        assert result[0][0]["id"] == "1"
        assert result[0][1] == 0  # depth 0
        assert result[1][0]["id"] == "1.1"
        assert result[1][1] == 1  # depth 1
        assert result[2][0]["id"] == "1.1.1"
        assert result[2][1] == 2  # depth 2
        assert result[3][0]["id"] == "1.2"
        assert result[3][1] == 1  # depth 1

    @patch("supervisor.tools.tiktoken")
    def test_count_subtasks_no_subtasks(self, mock_tiktoken, tmp_path):
        """Test counting subtasks when there are none."""
        from supervisor.tools import SupervisorTools

        mock_tiktoken.get_encoding.return_value = MagicMock()

        tools = SupervisorTools(
            instance_manager=MagicMock(),
            log_reader=MagicMock(),
            session_dir=tmp_path,
            context_manager=MagicMock(),
        )

        todo = {"id": "1", "description": "No subtasks"}

        total, completed = tools._count_subtasks(todo)

        assert total == 0
        assert completed == 0

    @patch("supervisor.tools.tiktoken")
    def test_count_subtasks_with_mixed_status(self, mock_tiktoken, tmp_path):
        """Test counting subtasks with mixed completion status."""
        from supervisor.tools import SupervisorTools

        mock_tiktoken.get_encoding.return_value = MagicMock()

        tools = SupervisorTools(
            instance_manager=MagicMock(),
            log_reader=MagicMock(),
            session_dir=tmp_path,
            context_manager=MagicMock(),
        )

        todo = {
            "id": "1",
            "description": "Parent",
            "subtasks": [
                {"id": "1.1", "status": "completed"},
                {"id": "1.2", "status": "pending"},
                {"id": "1.3", "status": "completed"},
            ],
        }

        total, completed = tools._count_subtasks(todo)

        assert total == 3
        assert completed == 2


class TestHandleToolCall:
    """Tests for tool call routing."""

    @pytest.mark.asyncio
    @patch("supervisor.tools.tiktoken")
    async def test_unknown_tool_returns_error(self, mock_tiktoken, tmp_path):
        """Test that unknown tool returns error message."""
        from supervisor.tools import SupervisorTools

        mock_tiktoken.get_encoding.return_value = MagicMock()

        tools = SupervisorTools(
            instance_manager=MagicMock(),
            log_reader=MagicMock(),
            session_dir=tmp_path,
            context_manager=MagicMock(),
        )

        result = await tools.handle_tool_call("unknown_tool", {})

        assert "Unknown tool" in result

    @pytest.mark.asyncio
    @patch("supervisor.tools.tiktoken")
    async def test_spawn_codex_missing_id_error(self, mock_tiktoken, tmp_path):
        """Test that spawn_codex without instance_id returns error."""
        from supervisor.tools import SupervisorTools

        mock_tiktoken.get_encoding.return_value = MagicMock()

        tools = SupervisorTools(
            instance_manager=MagicMock(),
            log_reader=MagicMock(),
            session_dir=tmp_path,
            context_manager=MagicMock(),
        )

        result = await tools.handle_tool_call("spawn_codex", {"task_description": "test"})

        assert "instance_id is required" in result

    @pytest.mark.asyncio
    @patch("supervisor.tools.tiktoken")
    async def test_spawn_codex_missing_task_error(self, mock_tiktoken, tmp_path):
        """Test that spawn_codex without task_description returns error."""
        from supervisor.tools import SupervisorTools

        mock_tiktoken.get_encoding.return_value = MagicMock()

        tools = SupervisorTools(
            instance_manager=MagicMock(),
            log_reader=MagicMock(),
            session_dir=tmp_path,
            context_manager=MagicMock(),
        )

        result = await tools.handle_tool_call("spawn_codex", {"instance_id": "test-1"})

        assert "task_description is required" in result

    @pytest.mark.asyncio
    @patch("supervisor.tools.tiktoken")
    async def test_terminate_instance_missing_id_error(self, mock_tiktoken, tmp_path):
        """Test that terminate_instance without instance_id returns error."""
        from supervisor.tools import SupervisorTools

        mock_tiktoken.get_encoding.return_value = MagicMock()

        tools = SupervisorTools(
            instance_manager=MagicMock(),
            log_reader=MagicMock(),
            session_dir=tmp_path,
            context_manager=MagicMock(),
        )

        result = await tools.handle_tool_call("terminate_instance", {})

        assert "instance_id is required" in result

    @pytest.mark.asyncio
    @patch("supervisor.tools.tiktoken")
    async def test_send_followup_missing_params_error(self, mock_tiktoken, tmp_path):
        """Test that send_followup without required params returns error."""
        from supervisor.tools import SupervisorTools

        mock_tiktoken.get_encoding.return_value = MagicMock()

        tools = SupervisorTools(
            instance_manager=MagicMock(),
            log_reader=MagicMock(),
            session_dir=tmp_path,
            context_manager=MagicMock(),
        )

        # Missing message
        result = await tools.handle_tool_call(
            "send_followup", {"instance_id": "test-1"}
        )
        assert "message is required" in result

        # Missing instance_id
        result = await tools.handle_tool_call(
            "send_followup", {"message": "hello"}
        )
        assert "instance_id is required" in result

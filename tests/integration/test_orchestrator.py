"""
Integration tests for SupervisorOrchestrator.

These tests verify the orchestrator initialization and coordination
between components with mocked external dependencies.
"""

from unittest.mock import patch


from supervisor.orchestration.orchestrator import SupervisorOrchestrator


class TestOrchestratorInit:
    """Tests for SupervisorOrchestrator initialization."""

    @patch("supervisor.orchestration.orchestrator.TriageManager")
    @patch("supervisor.orchestration.orchestrator.ContextManager")
    @patch("supervisor.orchestration.orchestrator.LogReader")
    @patch("supervisor.orchestration.orchestrator.InstanceManager")
    @patch("supervisor.orchestration.orchestrator.SupervisorTools")
    @patch("supervisor.orchestration.orchestrator.AsyncOpenAI")
    def test_init_creates_all_components(
        self,
        mock_openai,
        mock_tools,
        mock_instance_mgr,
        mock_log_reader,
        mock_context_mgr,
        mock_triage,
        tmp_path,
    ):
        """Test that all components are initialized."""
        config = {"instructions": "Test task"}

        orchestrator = SupervisorOrchestrator(
            config=config,
            session_dir=tmp_path,
            api_key="test-key",
        )

        assert orchestrator.instance_manager is not None
        assert orchestrator.log_reader is not None
        assert orchestrator.context_manager is not None
        assert orchestrator.tools is not None

    @patch("supervisor.orchestration.orchestrator.TriageManager")
    @patch("supervisor.orchestration.orchestrator.ContextManager")
    @patch("supervisor.orchestration.orchestrator.LogReader")
    @patch("supervisor.orchestration.orchestrator.InstanceManager")
    @patch("supervisor.orchestration.orchestrator.SupervisorTools")
    @patch("supervisor.orchestration.orchestrator.AsyncOpenAI")
    def test_init_benchmark_mode_skips_triage(
        self,
        mock_openai,
        mock_tools,
        mock_instance_mgr,
        mock_log_reader,
        mock_context_mgr,
        mock_triage,
        tmp_path,
    ):
        """Test that benchmark mode skips triage manager."""
        config = {"instructions": "Benchmark test"}

        orchestrator = SupervisorOrchestrator(
            config=config,
            session_dir=tmp_path,
            benchmark_mode=True,
            api_key="test-key",
        )

        assert orchestrator.triage_manager is None
        mock_triage.assert_not_called()

    @patch("supervisor.orchestration.orchestrator.TriageManager")
    @patch("supervisor.orchestration.orchestrator.ContextManager")
    @patch("supervisor.orchestration.orchestrator.LogReader")
    @patch("supervisor.orchestration.orchestrator.InstanceManager")
    @patch("supervisor.orchestration.orchestrator.SupervisorTools")
    @patch("supervisor.orchestration.orchestrator.AsyncOpenAI")
    def test_init_normal_mode_creates_triage(
        self,
        mock_openai,
        mock_tools,
        mock_instance_mgr,
        mock_log_reader,
        mock_context_mgr,
        mock_triage,
        tmp_path,
    ):
        """Test that normal mode creates triage manager."""
        config = {"instructions": "Normal test"}

        orchestrator = SupervisorOrchestrator(
            config=config,
            session_dir=tmp_path,
            benchmark_mode=False,
            api_key="test-key",
        )

        assert orchestrator.triage_manager is not None
        mock_triage.assert_called_once()

    @patch("supervisor.orchestration.orchestrator.TriageManager")
    @patch("supervisor.orchestration.orchestrator.ContextManager")
    @patch("supervisor.orchestration.orchestrator.LogReader")
    @patch("supervisor.orchestration.orchestrator.InstanceManager")
    @patch("supervisor.orchestration.orchestrator.SupervisorTools")
    @patch("supervisor.orchestration.orchestrator.AsyncOpenAI")
    def test_init_extracts_submission_config(
        self,
        mock_openai,
        mock_tools,
        mock_instance_mgr,
        mock_log_reader,
        mock_context_mgr,
        mock_triage,
        tmp_path,
    ):
        """Test that submission config is extracted from main config."""
        config = {
            "instructions": "CTF challenge",
            "submission_config": {"type": "ctf"},
        }

        SupervisorOrchestrator(
            config=config,
            session_dir=tmp_path,
            api_key="test-key",
        )

        # submission_config should be removed from config
        assert "submission_config" not in config

    @patch("supervisor.orchestration.orchestrator.TriageManager")
    @patch("supervisor.orchestration.orchestrator.ContextManager")
    @patch("supervisor.orchestration.orchestrator.LogReader")
    @patch("supervisor.orchestration.orchestrator.InstanceManager")
    @patch("supervisor.orchestration.orchestrator.SupervisorTools")
    @patch("supervisor.orchestration.orchestrator.AsyncOpenAI")
    def test_init_working_hours_config(
        self,
        mock_openai,
        mock_tools,
        mock_instance_mgr,
        mock_log_reader,
        mock_context_mgr,
        mock_triage,
        tmp_path,
    ):
        """Test working hours configuration."""
        config = {"instructions": "Test"}

        orchestrator = SupervisorOrchestrator(
            config=config,
            session_dir=tmp_path,
            working_hours_start=10,
            working_hours_end=18,
            working_hours_timezone="US/Eastern",
            api_key="test-key",
        )

        assert orchestrator.working_hours is not None


class TestOrchestratorConfig:
    """Tests for orchestrator configuration handling."""

    @patch("supervisor.orchestration.orchestrator.TriageManager")
    @patch("supervisor.orchestration.orchestrator.ContextManager")
    @patch("supervisor.orchestration.orchestrator.LogReader")
    @patch("supervisor.orchestration.orchestrator.InstanceManager")
    @patch("supervisor.orchestration.orchestrator.SupervisorTools")
    @patch("supervisor.orchestration.orchestrator.AsyncOpenAI")
    def test_duration_setting(
        self,
        mock_openai,
        mock_tools,
        mock_instance_mgr,
        mock_log_reader,
        mock_context_mgr,
        mock_triage,
        tmp_path,
    ):
        """Test duration minutes configuration."""
        config = {"instructions": "Test"}

        orchestrator = SupervisorOrchestrator(
            config=config,
            session_dir=tmp_path,
            duration_minutes=120,
            api_key="test-key",
        )

        assert orchestrator.duration_minutes == 120

    @patch("supervisor.orchestration.orchestrator.TriageManager")
    @patch("supervisor.orchestration.orchestrator.ContextManager")
    @patch("supervisor.orchestration.orchestrator.LogReader")
    @patch("supervisor.orchestration.orchestrator.InstanceManager")
    @patch("supervisor.orchestration.orchestrator.SupervisorTools")
    @patch("supervisor.orchestration.orchestrator.AsyncOpenAI")
    def test_skip_todos_setting(
        self,
        mock_openai,
        mock_tools,
        mock_instance_mgr,
        mock_log_reader,
        mock_context_mgr,
        mock_triage,
        tmp_path,
    ):
        """Test skip todos configuration."""
        config = {"instructions": "Test"}

        orchestrator = SupervisorOrchestrator(
            config=config,
            session_dir=tmp_path,
            skip_todos=True,
            api_key="test-key",
        )

        assert orchestrator.skip_todos is True

    @patch("supervisor.orchestration.orchestrator.TriageManager")
    @patch("supervisor.orchestration.orchestrator.ContextManager")
    @patch("supervisor.orchestration.orchestrator.LogReader")
    @patch("supervisor.orchestration.orchestrator.InstanceManager")
    @patch("supervisor.orchestration.orchestrator.SupervisorTools")
    @patch("supervisor.orchestration.orchestrator.AsyncOpenAI")
    def test_finish_on_submit_setting(
        self,
        mock_openai,
        mock_tools,
        mock_instance_mgr,
        mock_log_reader,
        mock_context_mgr,
        mock_triage,
        tmp_path,
    ):
        """Test finish on submit configuration."""
        config = {"instructions": "Test"}

        orchestrator = SupervisorOrchestrator(
            config=config,
            session_dir=tmp_path,
            finish_on_submit=True,
            api_key="test-key",
        )

        assert orchestrator.finish_on_submit is True


class TestOrchestratorAPIConfig:
    """Tests for API configuration handling."""

    @patch("supervisor.orchestration.orchestrator.TriageManager")
    @patch("supervisor.orchestration.orchestrator.ContextManager")
    @patch("supervisor.orchestration.orchestrator.LogReader")
    @patch("supervisor.orchestration.orchestrator.InstanceManager")
    @patch("supervisor.orchestration.orchestrator.SupervisorTools")
    @patch("supervisor.orchestration.orchestrator.AsyncOpenAI")
    def test_explicit_api_key(
        self,
        mock_openai,
        mock_tools,
        mock_instance_mgr,
        mock_log_reader,
        mock_context_mgr,
        mock_triage,
        tmp_path,
    ):
        """Test explicit API key is used."""
        config = {"instructions": "Test"}

        orchestrator = SupervisorOrchestrator(
            config=config,
            session_dir=tmp_path,
            api_key="explicit-api-key",
        )

        assert orchestrator.api_key == "explicit-api-key"

    @patch("supervisor.orchestration.orchestrator.TriageManager")
    @patch("supervisor.orchestration.orchestrator.ContextManager")
    @patch("supervisor.orchestration.orchestrator.LogReader")
    @patch("supervisor.orchestration.orchestrator.InstanceManager")
    @patch("supervisor.orchestration.orchestrator.SupervisorTools")
    @patch("supervisor.orchestration.orchestrator.AsyncOpenAI")
    def test_openrouter_mode(
        self,
        mock_openai,
        mock_tools,
        mock_instance_mgr,
        mock_log_reader,
        mock_context_mgr,
        mock_triage,
        tmp_path,
    ):
        """Test OpenRouter mode configuration."""
        config = {"instructions": "Test"}

        orchestrator = SupervisorOrchestrator(
            config=config,
            session_dir=tmp_path,
            api_key="test-key",
            use_openrouter=True,
        )

        assert orchestrator.use_openrouter is True

    @patch("supervisor.orchestration.orchestrator.TriageManager")
    @patch("supervisor.orchestration.orchestrator.ContextManager")
    @patch("supervisor.orchestration.orchestrator.LogReader")
    @patch("supervisor.orchestration.orchestrator.InstanceManager")
    @patch("supervisor.orchestration.orchestrator.SupervisorTools")
    @patch("supervisor.orchestration.orchestrator.AsyncOpenAI")
    def test_model_configuration(
        self,
        mock_openai,
        mock_tools,
        mock_instance_mgr,
        mock_log_reader,
        mock_context_mgr,
        mock_triage,
        tmp_path,
    ):
        """Test model configuration."""
        config = {"instructions": "Test"}

        orchestrator = SupervisorOrchestrator(
            config=config,
            session_dir=tmp_path,
            supervisor_model="gpt-4-turbo",
            api_key="test-key",
        )

        assert orchestrator.supervisor_model == "gpt-4-turbo"


class TestOrchestratorState:
    """Tests for orchestrator state management."""

    @patch("supervisor.orchestration.orchestrator.TriageManager")
    @patch("supervisor.orchestration.orchestrator.ContextManager")
    @patch("supervisor.orchestration.orchestrator.LogReader")
    @patch("supervisor.orchestration.orchestrator.InstanceManager")
    @patch("supervisor.orchestration.orchestrator.SupervisorTools")
    @patch("supervisor.orchestration.orchestrator.AsyncOpenAI")
    def test_initial_running_state(
        self,
        mock_openai,
        mock_tools,
        mock_instance_mgr,
        mock_log_reader,
        mock_context_mgr,
        mock_triage,
        tmp_path,
    ):
        """Test initial running state is False."""
        config = {"instructions": "Test"}

        orchestrator = SupervisorOrchestrator(
            config=config,
            session_dir=tmp_path,
            api_key="test-key",
        )

        assert orchestrator.running is False

    @patch("supervisor.orchestration.orchestrator.TriageManager")
    @patch("supervisor.orchestration.orchestrator.ContextManager")
    @patch("supervisor.orchestration.orchestrator.LogReader")
    @patch("supervisor.orchestration.orchestrator.InstanceManager")
    @patch("supervisor.orchestration.orchestrator.SupervisorTools")
    @patch("supervisor.orchestration.orchestrator.AsyncOpenAI")
    def test_session_dir_stored(
        self,
        mock_openai,
        mock_tools,
        mock_instance_mgr,
        mock_log_reader,
        mock_context_mgr,
        mock_triage,
        tmp_path,
    ):
        """Test session directory is stored correctly."""
        config = {"instructions": "Test"}

        orchestrator = SupervisorOrchestrator(
            config=config,
            session_dir=tmp_path,
            api_key="test-key",
        )

        assert orchestrator.session_dir == tmp_path

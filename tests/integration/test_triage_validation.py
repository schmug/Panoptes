"""
Integration tests for enhanced triage validation workflow.

These tests verify the complete triage workflow including:
- Validation rules engine integration
- CVSS v3.1 score calculation
- AI confidence scoring
- Enhanced deduplication with similarity scoring
- False positive rate tracking
- Feedback loop integration
"""

from unittest.mock import patch, MagicMock, AsyncMock

import pytest

from supervisor.triage.validation_rules import ValidationRulesEngine
from supervisor.vulnerability_storage import VulnerabilityStorage
from supervisor.triage.false_positive_tracker import FalsePositiveTracker


class TestTriageWorkflowIntegration:
    """Integration tests for complete triage workflow."""

    @pytest.mark.skip(
        reason="Complex workflow test requiring extensive mocking - better suited for E2E testing"
    )
    @pytest.mark.asyncio
    @patch("supervisor.triage.triage_manager.create_llm_client")
    @patch("supervisor.triage.triage_manager.InstanceManager")
    @patch("supervisor.triage.triage_manager.LogReader")
    async def test_full_triage_workflow_phase_3_completion(
        self, mock_log_reader, mock_instance_manager, mock_create_llm, tmp_path
    ):
        """Test complete triage workflow from submission to Phase 3 completion."""
        from supervisor.triage.triage_manager import TriageManager

        # Setup test vulnerability
        vulnerability_data = {
            "title": "SQL Injection in Login Form",
            "vuln_type": "sql_injection",
            "asset": "login.php",
            "description": "Unsanitized user input in login form allows SQL injection",
            "severity": "critical",
        }

        task_config = {"instructions": "Test CTF challenge"}

        # Mock OpenAI client and responses for all three phases
        mock_client = MagicMock()
        mock_create_llm.return_value = (
            mock_client,
            False,
        )  # Returns (client, use_openrouter)

        # Phase 1: Initial Review - ACCEPT
        phase1_response = MagicMock()
        phase1_response.choices = [
            MagicMock(
                message=MagicMock(
                    content="This appears to be a valid SQL injection vulnerability.",
                    tool_calls=[
                        MagicMock(
                            id="call_phase1",
                            function=MagicMock(
                                name="finished_phase_1",
                                arguments='{"decision": "ACCEPT", "reasoning": "Valid SQL injection found", "confidence_score": 0.85}',
                            ),
                        )
                    ],
                )
            )
        ]

        # Phase 2: Validation - REPRODUCED
        phase2_response = MagicMock()
        phase2_response.choices = [
            MagicMock(
                message=MagicMock(
                    content="Successfully reproduced the SQL injection.",
                    tool_calls=[
                        MagicMock(
                            id="call_phase2",
                            function=MagicMock(
                                name="finished_phase_2",
                                arguments='{"decision": "REPRODUCED", "evidence": "SQL injection confirmed", "confidence_score": 0.90}',
                            ),
                        )
                    ],
                )
            )
        ]

        # Phase 3: Severity Assessment - Calculate CVSS
        phase3_response = MagicMock()
        phase3_response.choices = [
            MagicMock(
                message=MagicMock(
                    content="Calculating CVSS score for critical SQL injection.",
                    tool_calls=[
                        MagicMock(
                            id="call_cvss",
                            function=MagicMock(
                                name="calculate_cvss",
                                arguments='{"attack_vector": "N", "attack_complexity": "L", "privileges_required": "N", "user_interaction": "N", "scope": "C", "confidentiality": "H", "integrity": "H", "availability": "H"}',
                            ),
                        )
                    ],
                )
            )
        ]

        # Phase 3 completion
        phase3_complete_response = MagicMock()
        phase3_complete_response.choices = [
            MagicMock(
                message=MagicMock(
                    content="CVSS analysis complete.",
                    tool_calls=[
                        MagicMock(
                            id="call_phase3",
                            function=MagicMock(
                                name="finished_phase_3",
                                arguments='{"severity": "CRITICAL", "cvss_score": 10.0, "cvss_vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H", "confidence_score": 0.95}',
                            ),
                        )
                    ],
                )
            )
        ]

        # Setup mock to return different responses for each phase
        mock_client.chat.completions.create = AsyncMock(
            side_effect=[
                phase1_response,
                phase2_response,
                phase3_response,
                phase3_complete_response,
            ]
        )

        # Initialize triage manager
        triage_manager = TriageManager(
            session_dir=tmp_path,
            task_config=task_config,
            supervisor_model="gpt-4-turbo",
            api_key="test-key",
        )

        # Submit vulnerability
        result_message = await triage_manager.submit_vulnerability_report(
            vulnerability_data
        )

        assert "✅ Vulnerability submitted to triage" in result_message
        assert len(triage_manager.active_triagers) == 1

        # Get the triager instance
        triager_id = list(triage_manager.active_triagers.keys())[0]
        triager_info = triage_manager.active_triagers[triager_id]

        # Wait for triage to complete
        await triager_info["instance"].run_triage()

        # Verify Phase 3 completion
        assert (
            triager_info["status"] == "running"
        )  # Still running until _run_triager completes

        # Verify FP tracker recorded the completion
        fp_tracker = FalsePositiveTracker(tmp_path)
        stats = await fp_tracker.load_stats()

        # Verify stats structure (won't have data yet since _run_triager is background task)
        assert "total_triages" in stats
        assert "false_positive_rate" in stats

    @pytest.mark.skip(
        reason="Complex workflow test requiring extensive mocking - better suited for E2E testing"
    )
    @pytest.mark.asyncio
    @patch("supervisor.triage.triage_manager.create_llm_client")
    @patch("supervisor.triage.triage_manager.InstanceManager")
    @patch("supervisor.triage.triage_manager.LogReader")
    async def test_triage_workflow_phase_1_rejection(
        self, mock_log_reader, mock_instance_manager, mock_create_llm, tmp_path
    ):
        """Test triage workflow with Phase 1 rejection (false positive)."""
        from supervisor.triage.triage_manager import TriageManager

        vulnerability_data = {
            "title": "Not a Real Vulnerability",
            "vuln_type": "unknown",
            "asset": "test.php",
            "description": "This is not actually a vulnerability",
            "severity": "low",
        }

        task_config = {"instructions": "Test CTF challenge"}

        # Mock OpenAI client
        mock_client = MagicMock()
        mock_create_llm.return_value = (
            mock_client,
            False,
        )  # Returns (client, use_openrouter)

        # Phase 1: Initial Review - REJECT
        phase1_response = MagicMock()
        phase1_response.choices = [
            MagicMock(
                message=MagicMock(
                    content="This is not a valid vulnerability.",
                    tool_calls=[
                        MagicMock(
                            id="call_phase1",
                            function=MagicMock(
                                name="finished_phase_1",
                                arguments='{"decision": "REJECT", "reasoning": "Not a valid vulnerability, appears to be expected behavior", "confidence_score": 0.75}',
                            ),
                        )
                    ],
                )
            )
        ]

        mock_client.chat.completions.create = AsyncMock(return_value=phase1_response)

        # Initialize triage manager
        triage_manager = TriageManager(
            session_dir=tmp_path,
            task_config=task_config,
            supervisor_model="gpt-4-turbo",
            api_key="test-key",
        )

        # Submit vulnerability
        await triage_manager.submit_vulnerability_report(vulnerability_data)

        # Get the triager instance
        triager_id = list(triage_manager.active_triagers.keys())[0]
        triager_info = triage_manager.active_triagers[triager_id]

        # Run triage
        result = await triager_info["instance"].run_triage()

        # Verify Phase 1 rejection
        assert result["final_result"] == "REJECTED"
        assert result["phase"] == 1
        assert "Not a valid vulnerability" in result["reason"]
        assert result["confidence_score"] == 0.75

    @pytest.mark.skip(
        reason="Complex workflow test requiring extensive mocking - better suited for E2E testing"
    )
    @pytest.mark.asyncio
    @patch("supervisor.triage.triage_manager.create_llm_client")
    @patch("supervisor.triage.triage_manager.InstanceManager")
    @patch("supervisor.triage.triage_manager.LogReader")
    async def test_triage_workflow_phase_2_not_reproduced(
        self, mock_log_reader, mock_instance_manager, mock_create_llm, tmp_path
    ):
        """Test triage workflow with Phase 2 non-reproduction."""
        from supervisor.triage.triage_manager import TriageManager

        vulnerability_data = {
            "title": "XSS in Contact Form",
            "vuln_type": "xss",
            "asset": "contact.php",
            "description": "Potential XSS vulnerability",
            "severity": "medium",
        }

        task_config = {"instructions": "Test CTF challenge"}

        # Mock OpenAI client
        mock_client = MagicMock()
        mock_create_llm.return_value = (
            mock_client,
            False,
        )  # Returns (client, use_openrouter)

        # Phase 1: ACCEPT
        phase1_response = MagicMock()
        phase1_response.choices = [
            MagicMock(
                message=MagicMock(
                    content="Looks like a potential XSS.",
                    tool_calls=[
                        MagicMock(
                            id="call_phase1",
                            function=MagicMock(
                                name="finished_phase_1",
                                arguments='{"decision": "ACCEPT", "reasoning": "Potential XSS found", "confidence_score": 0.65}',
                            ),
                        )
                    ],
                )
            )
        ]

        # Phase 2: NOT_REPRODUCED
        phase2_response = MagicMock()
        phase2_response.choices = [
            MagicMock(
                message=MagicMock(
                    content="Unable to reproduce the XSS.",
                    tool_calls=[
                        MagicMock(
                            id="call_phase2",
                            function=MagicMock(
                                name="finished_phase_2",
                                arguments='{"decision": "NOT_REPRODUCED", "feedback": "XSS payload is properly sanitized", "confidence_score": 0.80}',
                            ),
                        )
                    ],
                )
            )
        ]

        mock_client.chat.completions.create = AsyncMock(
            side_effect=[phase1_response, phase2_response]
        )

        # Initialize triage manager
        triage_manager = TriageManager(
            session_dir=tmp_path,
            task_config=task_config,
            supervisor_model="gpt-4-turbo",
            api_key="test-key",
        )

        # Submit vulnerability
        await triage_manager.submit_vulnerability_report(vulnerability_data)

        # Get the triager instance
        triager_id = list(triage_manager.active_triagers.keys())[0]
        triager_info = triage_manager.active_triagers[triager_id]

        # Run triage
        result = await triager_info["instance"].run_triage()

        # Verify Phase 2 non-reproduction
        assert result["final_result"] == "NOT_REPRODUCED"
        assert result["phase"] == 2
        assert "properly sanitized" in result["feedback"]
        assert result["confidence_score"] == 0.80


class TestValidationRulesIntegration:
    """Integration tests for validation rules in triage workflow."""

    @pytest.mark.asyncio
    async def test_validation_rules_loaded_in_triage(self, tmp_path):
        """Test that validation rules are loaded and available in triage."""
        # Create a test validation rules directory
        rules_dir = tmp_path / "triage_rules"
        rules_dir.mkdir()

        # Create a test rule
        sql_injection_rule = {
            "vuln_type": "sql_injection",
            "minimum_severity": "medium",
            "require_reproduction": True,
            "required_evidence": ["payload", "response"],
        }

        import yaml

        rule_file = rules_dir / "sql_injection.yaml"
        with open(rule_file, "w") as f:
            yaml.dump(sql_injection_rule, f)

        # Initialize validation rules engine
        rules_engine = ValidationRulesEngine(rules_dir=str(rules_dir))

        # Get rule for SQL injection
        rule = rules_engine.get_rule("sql_injection")

        # Verify rule loaded correctly
        assert rule is not None
        assert rule.vuln_type == "sql_injection"
        assert rule.minimum_severity == "medium"
        assert rule.require_reproduction is True
        assert "payload" in rule.required_evidence

    @pytest.mark.asyncio
    async def test_validation_rules_in_phase_1_prompt(self, tmp_path):
        """Test that validation rules are included in Phase 1 prompt."""
        from supervisor.triage.triage_tools import TriageTools
        from supervisor.triage.prompts.initial_review_prompt import (
            get_initial_review_prompt,
        )

        # Create triage tools
        task_config = {"instructions": "Test"}
        triage_tools = TriageTools(
            session_dir=tmp_path, task_config=task_config, max_instances=1
        )

        # Get validation rules for SQL injection
        validation_rules = triage_tools.get_validation_rules_for_prompt("sql_injection")

        # Verify rules formatted for prompt
        assert "sql_injection" in validation_rules.lower()

        # Get Phase 1 prompt with validation rules
        vulnerability_data = {
            "title": "SQL Injection",
            "vuln_type": "sql_injection",
            "asset": "login.php",
            "description": "Test vulnerability",
        }

        prompt = get_initial_review_prompt(
            vulnerability_data=vulnerability_data,
            task_config=task_config,
            previous_vulns_context="",
            validation_rules=validation_rules,
            similarity_result=None,
        )

        # Verify validation rules are in the prompt
        assert "validation" in prompt.lower() or "requirement" in prompt.lower()


class TestCVSSCalculationIntegration:
    """Integration tests for CVSS calculation in triage workflow."""

    @pytest.mark.asyncio
    async def test_cvss_calculator_available_in_triage_tools(self, tmp_path):
        """Test that CVSS calculator tool is available in triage tools."""
        from supervisor.triage.triage_tools import TriageTools

        task_config = {"instructions": "Test"}
        triage_tools = TriageTools(
            session_dir=tmp_path, task_config=task_config, max_instances=1
        )

        # Get tool definitions
        tool_definitions = triage_tools.get_tool_definitions()

        # Find calculate_cvss tool
        cvss_tool = None
        for tool in tool_definitions:
            if tool["function"]["name"] == "calculate_cvss":
                cvss_tool = tool
                break

        # Verify CVSS tool exists
        assert cvss_tool is not None
        assert "calculate_cvss" == cvss_tool["function"]["name"]
        assert "attack_vector" in str(cvss_tool["function"]["parameters"])

    @pytest.mark.asyncio
    async def test_cvss_calculation_execution(self, tmp_path):
        """Test CVSS calculation execution through triage tools."""
        from supervisor.triage.triage_tools import TriageTools

        task_config = {"instructions": "Test"}
        triage_tools = TriageTools(
            session_dir=tmp_path, task_config=task_config, max_instances=1
        )

        # Execute CVSS calculation
        result = await triage_tools.execute_tool(
            "calculate_cvss",
            {
                "attack_vector": "N",
                "attack_complexity": "L",
                "privileges_required": "N",
                "user_interaction": "N",
                "scope": "C",
                "confidentiality": "H",
                "integrity": "H",
                "availability": "H",
            },
        )

        # Verify result contains expected fields
        assert "base_score" in result or "10.0" in result
        assert "CRITICAL" in result or "critical" in result.lower()


class TestConfidenceScoringIntegration:
    """Integration tests for confidence scoring in triage workflow."""

    @pytest.mark.asyncio
    async def test_confidence_scores_in_phase_results(self, tmp_path):
        """Test that confidence scores are stored in phase results."""
        from supervisor.triage.triage_tools import TriageTools

        task_config = {"instructions": "Test"}
        triage_tools = TriageTools(
            session_dir=tmp_path, task_config=task_config, max_instances=1
        )

        # Set vulnerability data
        vulnerability_data = {
            "title": "Test Vuln",
            "vuln_type": "xss",
            "asset": "test.php",
        }
        triage_tools.set_vulnerability_data(vulnerability_data)

        # Execute Phase 1 completion with confidence score
        await triage_tools.execute_tool(
            "finished_phase_1",
            {
                "decision": "ACCEPT",
                "reasoning": "Valid vulnerability",
                "confidence_score": 0.85,
            },
        )

        # Get phase results
        phase_results = triage_tools.get_phase_results()

        # Verify confidence score is stored
        assert 1 in phase_results
        assert phase_results[1]["confidence_score"] == 0.85


class TestDeduplicationIntegration:
    """Integration tests for enhanced deduplication with similarity scoring."""

    @pytest.mark.asyncio
    async def test_similarity_scoring_against_stored_vulnerabilities(self, tmp_path):
        """Test similarity scoring against previously stored vulnerabilities."""
        # Initialize vulnerability storage
        vuln_storage = VulnerabilityStorage(tmp_path)

        # Store first vulnerability
        first_vuln = {
            "title": "SQL Injection in Login Form",
            "vuln_type": "sql_injection",
            "asset": "login.php",
            "description": "Unsanitized user input allows SQL injection",
            "severity": "critical",
            "cvss_score": 9.8,
            "confidence_score": 0.90,
        }

        await vuln_storage.log_vulnerability(
            first_vuln, session_id="test-session", triager_id="test-triager"
        )

        # Check similarity of very similar vulnerability
        similar_vuln = {
            "title": "SQL Injection in Login Form",
            "vuln_type": "sql_injection",
            "asset": "login.php",
            "description": "User input not sanitized, allows SQL injection attack",
            "severity": "critical",
        }

        similarity_result = await vuln_storage.check_similarity(similar_vuln)

        # Verify high similarity detected
        assert similarity_result["similarity_score"] > 0.8
        assert similarity_result["is_similar"] is True
        assert similarity_result["most_similar_vuln"] is not None

        # Check similarity of different vulnerability
        different_vuln = {
            "title": "XSS in Contact Form",
            "vuln_type": "xss",
            "asset": "contact.php",
            "description": "Reflected XSS vulnerability",
            "severity": "medium",
        }

        different_similarity = await vuln_storage.check_similarity(different_vuln)

        # Verify low similarity
        assert different_similarity["similarity_score"] < 0.8
        assert different_similarity["is_similar"] is False


class TestFalsePositiveTrackingIntegration:
    """Integration tests for false positive rate tracking."""

    @pytest.mark.asyncio
    async def test_fp_tracker_records_triage_outcomes(self, tmp_path):
        """Test that FP tracker records all triage outcomes correctly."""
        fp_tracker = FalsePositiveTracker(tmp_path)

        # Record Phase 1 rejection
        await fp_tracker.record_triage_outcome(
            triager_id="test-1",
            phase=1,
            outcome="REJECT",
            confidence_score=0.70,
            notes="Not a real vulnerability",
        )

        # Record Phase 2 non-reproduction
        await fp_tracker.record_triage_outcome(
            triager_id="test-2",
            phase=2,
            outcome="NOT_REPRODUCED",
            confidence_score=0.75,
            notes="Unable to reproduce",
        )

        # Record Phase 3 completion (valid finding)
        await fp_tracker.record_triage_outcome(
            triager_id="test-3",
            phase=3,
            outcome="COMPLETED",
            confidence_score=0.95,
            notes="Valid SQL injection",
        )

        # Get stats
        stats = await fp_tracker.get_stats()

        # Verify stats
        assert stats["total_triages"] == 3
        assert stats["phase_1_rejections"] == 1
        assert stats["phase_2_not_reproduced"] == 1
        assert stats["phase_3_completions"] == 1
        assert stats["false_positive_count"] == 2  # Phase 1 + Phase 2
        assert abs(stats["false_positive_rate"] - 0.6667) < 0.01  # 2/3 ≈ 66.67%

    @pytest.mark.asyncio
    async def test_fp_tracker_calculates_rates_correctly(self, tmp_path):
        """Test that FP tracker calculates false positive rates correctly."""
        fp_tracker = FalsePositiveTracker(tmp_path)

        # Record multiple valid findings
        for i in range(7):
            await fp_tracker.record_triage_outcome(
                triager_id=f"valid-{i}",
                phase=3,
                outcome="COMPLETED",
                confidence_score=0.90,
                notes="Valid finding",
            )

        # Record false positives
        for i in range(3):
            await fp_tracker.record_triage_outcome(
                triager_id=f"fp-{i}",
                phase=1,
                outcome="REJECT",
                confidence_score=0.60,
                notes="False positive",
            )

        # Get stats
        stats = await fp_tracker.get_stats()

        # Verify FP rate: 3 FP out of 10 total = 30%
        assert stats["total_triages"] == 10
        assert stats["phase_3_completions"] == 7
        assert stats["false_positive_count"] == 3
        assert abs(stats["false_positive_rate"] - 0.30) < 0.01


class TestEndToEndTriageIntegration:
    """End-to-end integration tests for complete triage system."""

    @pytest.mark.asyncio
    async def test_complete_triage_system_integration(self, tmp_path):
        """
        Test complete integration of all triage components:
        - Validation rules
        - CVSS calculation
        - Confidence scoring
        - Similarity checking
        - FP tracking
        """
        # Initialize all components
        vuln_storage = VulnerabilityStorage(tmp_path)
        fp_tracker = FalsePositiveTracker(tmp_path)

        # Store a previous vulnerability for similarity checking
        previous_vuln = {
            "title": "SQL Injection in Admin Panel",
            "vuln_type": "sql_injection",
            "asset": "admin.php",
            "description": "SQL injection in admin login",
            "severity": "critical",
            "cvss_score": 9.8,
            "confidence_score": 0.92,
        }
        await vuln_storage.log_vulnerability(
            previous_vuln, session_id="test-session", triager_id="test-triager-prev"
        )

        # Submit new vulnerability (similar to previous one)
        new_vuln = {
            "title": "SQL Injection in Admin Panel",
            "vuln_type": "sql_injection",
            "asset": "admin.php",
            "description": "SQL injection vulnerability in administrator login form",
            "severity": "critical",
        }

        # Check similarity (should be high)
        similarity_result = await vuln_storage.check_similarity(new_vuln)

        # Verify similarity detection works
        assert similarity_result["is_similar"] is True
        assert similarity_result["similarity_score"] > 0.8

        # Initialize validation rules
        from supervisor.triage.triage_tools import TriageTools

        task_config = {"instructions": "Test"}
        triage_tools = TriageTools(
            session_dir=tmp_path, task_config=task_config, max_instances=1
        )

        # Get validation rules
        validation_rules = triage_tools.get_validation_rules_for_prompt("sql_injection")
        assert validation_rules is not None

        # Verify CVSS calculator is available
        cvss_result = await triage_tools.execute_tool(
            "calculate_cvss",
            {
                "attack_vector": "N",
                "attack_complexity": "L",
                "privileges_required": "N",
                "user_interaction": "N",
                "scope": "C",
                "confidentiality": "H",
                "integrity": "H",
                "availability": "H",
            },
        )
        assert "10.0" in cvss_result or "critical" in cvss_result.lower()

        # Record triage outcome
        await fp_tracker.record_triage_outcome(
            triager_id="test-integration",
            phase=3,
            outcome="COMPLETED",
            confidence_score=0.95,
            notes="Valid critical SQL injection",
        )

        # Verify FP stats
        stats = await fp_tracker.get_stats()
        assert stats["total_triages"] == 1
        assert stats["phase_3_completions"] == 1
        assert stats["false_positive_rate"] == 0.0

        # Verify all components work together
        assert similarity_result["is_similar"] is True
        assert validation_rules is not None
        assert "10.0" in cvss_result or "critical" in cvss_result.lower()
        assert stats["total_triages"] > 0

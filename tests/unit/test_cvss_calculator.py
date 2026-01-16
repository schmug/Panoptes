"""
Unit tests for the CVSSCalculator class.

These tests verify CVSS v3.1 base score calculation, metric validation,
vector parsing, and severity rating functionality.
"""

from supervisor.triage.cvss_calculator import CVSSCalculator, CVSSMetrics


class TestCVSSMetrics:
    """Tests for CVSSMetrics data class."""

    def test_valid_metrics(self):
        """Test validation of valid CVSS metrics."""
        metrics = CVSSMetrics(
            AV="N",
            AC="L",
            PR="N",
            UI="N",
            S="U",
            C="H",
            I="H",
            A="H",
        )
        is_valid, error = metrics.validate()
        assert is_valid is True
        assert error is None

    def test_invalid_attack_vector(self):
        """Test validation fails with invalid Attack Vector."""
        metrics = CVSSMetrics(
            AV="X",  # Invalid
            AC="L",
            PR="N",
            UI="N",
            S="U",
            C="H",
            I="H",
            A="H",
        )
        is_valid, error = metrics.validate()
        assert is_valid is False
        assert "Invalid Attack Vector" in error

    def test_invalid_attack_complexity(self):
        """Test validation fails with invalid Attack Complexity."""
        metrics = CVSSMetrics(
            AV="N",
            AC="M",  # Invalid
            PR="N",
            UI="N",
            S="U",
            C="H",
            I="H",
            A="H",
        )
        is_valid, error = metrics.validate()
        assert is_valid is False
        assert "Invalid Attack Complexity" in error

    def test_invalid_privileges_required(self):
        """Test validation fails with invalid Privileges Required."""
        metrics = CVSSMetrics(
            AV="N",
            AC="L",
            PR="X",  # Invalid
            UI="N",
            S="U",
            C="H",
            I="H",
            A="H",
        )
        is_valid, error = metrics.validate()
        assert is_valid is False
        assert "Invalid Privileges Required" in error

    def test_invalid_user_interaction(self):
        """Test validation fails with invalid User Interaction."""
        metrics = CVSSMetrics(
            AV="N",
            AC="L",
            PR="N",
            UI="X",  # Invalid
            S="U",
            C="H",
            I="H",
            A="H",
        )
        is_valid, error = metrics.validate()
        assert is_valid is False
        assert "Invalid User Interaction" in error

    def test_invalid_scope(self):
        """Test validation fails with invalid Scope."""
        metrics = CVSSMetrics(
            AV="N",
            AC="L",
            PR="N",
            UI="N",
            S="X",  # Invalid
            C="H",
            I="H",
            A="H",
        )
        is_valid, error = metrics.validate()
        assert is_valid is False
        assert "Invalid Scope" in error

    def test_invalid_confidentiality(self):
        """Test validation fails with invalid Confidentiality."""
        metrics = CVSSMetrics(
            AV="N",
            AC="L",
            PR="N",
            UI="N",
            S="U",
            C="X",  # Invalid
            I="H",
            A="H",
        )
        is_valid, error = metrics.validate()
        assert is_valid is False
        assert "Invalid Confidentiality" in error

    def test_invalid_integrity(self):
        """Test validation fails with invalid Integrity."""
        metrics = CVSSMetrics(
            AV="N",
            AC="L",
            PR="N",
            UI="N",
            S="U",
            C="H",
            I="X",  # Invalid
            A="H",
        )
        is_valid, error = metrics.validate()
        assert is_valid is False
        assert "Invalid Integrity" in error

    def test_invalid_availability(self):
        """Test validation fails with invalid Availability."""
        metrics = CVSSMetrics(
            AV="N",
            AC="L",
            PR="N",
            UI="N",
            S="U",
            C="H",
            I="H",
            A="X",  # Invalid
        )
        is_valid, error = metrics.validate()
        assert is_valid is False
        assert "Invalid Availability" in error

    def test_to_vector(self):
        """Test CVSS vector string generation."""
        metrics = CVSSMetrics(
            AV="N",
            AC="L",
            PR="N",
            UI="N",
            S="U",
            C="H",
            I="H",
            A="H",
        )
        vector = metrics.to_vector()
        assert vector == "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H"

    def test_to_vector_with_different_values(self):
        """Test vector generation with different metric values."""
        metrics = CVSSMetrics(
            AV="A",
            AC="H",
            PR="L",
            UI="R",
            S="C",
            C="L",
            I="N",
            A="L",
        )
        vector = metrics.to_vector()
        assert vector == "CVSS:3.1/AV:A/AC:H/PR:L/UI:R/S:C/C:L/I:N/A:L"


class TestCVSSCalculatorInit:
    """Tests for CVSSCalculator initialization."""

    def test_initialization(self):
        """Test calculator initialization."""
        calculator = CVSSCalculator()
        assert calculator is not None


class TestCVSSCalculatorScoreCalculation:
    """Tests for CVSS score calculation with known test vectors."""

    def test_critical_score_network_attack(self):
        """Test Critical severity: Network-based remote code execution."""
        calculator = CVSSCalculator()
        result = calculator.calculate(
            AV="N",  # Network
            AC="L",  # Low complexity
            PR="N",  # No privileges
            UI="N",  # No interaction
            S="U",   # Unchanged scope
            C="H",   # High confidentiality impact
            I="H",   # High integrity impact
            A="H",   # High availability impact
        )

        assert result["valid"] is True
        assert result["error"] is None
        assert result["score"] == 9.8
        assert result["severity"] == "Critical"
        assert result["vector"] == "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H"

    def test_high_score_local_privilege_escalation(self):
        """Test High severity: Local privilege escalation."""
        calculator = CVSSCalculator()
        result = calculator.calculate(
            AV="L",  # Local
            AC="L",  # Low complexity
            PR="L",  # Low privileges
            UI="N",  # No interaction
            S="U",   # Unchanged scope
            C="H",   # High confidentiality impact
            I="H",   # High integrity impact
            A="H",   # High availability impact
        )

        assert result["valid"] is True
        assert result["error"] is None
        assert result["score"] == 7.8
        assert result["severity"] == "High"
        assert result["vector"] == "CVSS:3.1/AV:L/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H"

    def test_medium_score_information_disclosure(self):
        """Test Medium severity: Information disclosure."""
        calculator = CVSSCalculator()
        result = calculator.calculate(
            AV="N",  # Network
            AC="L",  # Low complexity
            PR="N",  # No privileges
            UI="N",  # No interaction
            S="U",   # Unchanged scope
            C="L",   # Low confidentiality impact
            I="N",   # No integrity impact
            A="N",   # No availability impact
        )

        assert result["valid"] is True
        assert result["error"] is None
        assert result["score"] == 5.3
        assert result["severity"] == "Medium"
        assert result["vector"] == "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N"

    def test_low_score_authenticated_xss(self):
        """Test Low severity: Authenticated XSS."""
        calculator = CVSSCalculator()
        result = calculator.calculate(
            AV="N",  # Network
            AC="L",  # Low complexity
            PR="H",  # High privileges
            UI="R",  # Requires interaction
            S="U",   # Unchanged scope
            C="L",   # Low confidentiality impact
            I="L",   # Low integrity impact
            A="N",   # No availability impact
        )

        assert result["valid"] is True
        assert result["error"] is None
        assert result["score"] == 3.5
        assert result["severity"] == "Low"
        assert result["vector"] == "CVSS:3.1/AV:N/AC:L/PR:H/UI:R/S:U/C:L/I:L/A:N"

    def test_none_score_no_impact(self):
        """Test None severity: No impact."""
        calculator = CVSSCalculator()
        result = calculator.calculate(
            AV="N",  # Network
            AC="L",  # Low complexity
            PR="N",  # No privileges
            UI="N",  # No interaction
            S="U",   # Unchanged scope
            C="N",   # No confidentiality impact
            I="N",   # No integrity impact
            A="N",   # No availability impact
        )

        assert result["valid"] is True
        assert result["error"] is None
        assert result["score"] == 0.0
        assert result["severity"] == "None"

    def test_scope_changed_increases_score(self):
        """Test that changed scope increases the score."""
        calculator = CVSSCalculator()

        # Calculate with unchanged scope
        result_unchanged = calculator.calculate(
            AV="N", AC="L", PR="L", UI="N", S="U", C="H", I="H", A="N"
        )

        # Calculate with changed scope (same other metrics)
        result_changed = calculator.calculate(
            AV="N", AC="L", PR="L", UI="N", S="C", C="H", I="H", A="N"
        )

        assert result_unchanged["valid"] is True
        assert result_changed["valid"] is True
        assert result_changed["score"] > result_unchanged["score"]

    def test_privileges_required_depends_on_scope(self):
        """Test that PR weight depends on Scope."""
        calculator = CVSSCalculator()

        # Same metrics, different scope
        result_unchanged = calculator.calculate(
            AV="N", AC="L", PR="L", UI="N", S="U", C="H", I="L", A="N"
        )

        result_changed = calculator.calculate(
            AV="N", AC="L", PR="L", UI="N", S="C", C="H", I="L", A="N"
        )

        # Changed scope should have higher score
        assert result_changed["score"] > result_unchanged["score"]

    def test_case_insensitive_input(self):
        """Test that calculator accepts lowercase input."""
        calculator = CVSSCalculator()
        result = calculator.calculate(
            AV="n", AC="l", PR="n", UI="n", S="u", C="h", I="h", A="h"
        )

        assert result["valid"] is True
        assert result["score"] == 9.8


class TestCVSSCalculatorInvalidInput:
    """Tests for error handling with invalid input."""

    def test_invalid_metric_returns_error(self):
        """Test that invalid metrics return error result."""
        calculator = CVSSCalculator()
        result = calculator.calculate(
            AV="X",  # Invalid
            AC="L",
            PR="N",
            UI="N",
            S="U",
            C="H",
            I="H",
            A="H",
        )

        assert result["valid"] is False
        assert result["error"] is not None
        assert "Invalid Attack Vector" in result["error"]
        assert result["score"] == 0.0
        assert result["severity"] == "None"
        assert result["vector"] == ""

    def test_multiple_invalid_metrics_first_error(self):
        """Test that first invalid metric is reported."""
        calculator = CVSSCalculator()
        result = calculator.calculate(
            AV="X",  # Invalid
            AC="Y",  # Also invalid
            PR="N",
            UI="N",
            S="U",
            C="H",
            I="H",
            A="H",
        )

        assert result["valid"] is False
        assert result["error"] is not None


class TestCVSSCalculatorDictInput:
    """Tests for calculate_from_dict method."""

    def test_calculate_from_valid_dict(self):
        """Test calculation from valid metrics dictionary."""
        calculator = CVSSCalculator()
        metrics = {
            "AV": "N",
            "AC": "L",
            "PR": "N",
            "UI": "N",
            "S": "U",
            "C": "H",
            "I": "H",
            "A": "H",
        }
        result = calculator.calculate_from_dict(metrics)

        assert result["valid"] is True
        assert result["score"] == 9.8
        assert result["severity"] == "Critical"

    def test_calculate_from_dict_missing_keys(self):
        """Test that missing keys return error."""
        calculator = CVSSCalculator()
        metrics = {
            "AV": "N",
            "AC": "L",
            # Missing other keys
        }
        result = calculator.calculate_from_dict(metrics)

        assert result["valid"] is False
        assert result["error"] is not None
        assert "Missing required metrics" in result["error"]
        assert result["score"] == 0.0

    def test_calculate_from_dict_with_extra_keys(self):
        """Test that extra keys are ignored."""
        calculator = CVSSCalculator()
        metrics = {
            "AV": "N",
            "AC": "L",
            "PR": "N",
            "UI": "N",
            "S": "U",
            "C": "H",
            "I": "H",
            "A": "H",
            "extra_key": "ignored",
        }
        result = calculator.calculate_from_dict(metrics)

        assert result["valid"] is True
        assert result["score"] == 9.8

    def test_calculate_from_empty_dict(self):
        """Test that empty dict returns error."""
        calculator = CVSSCalculator()
        result = calculator.calculate_from_dict({})

        assert result["valid"] is False
        assert "Missing required metrics" in result["error"]


class TestCVSSCalculatorVectorParsing:
    """Tests for parse_vector method."""

    def test_parse_valid_vector(self):
        """Test parsing a valid CVSS vector string."""
        calculator = CVSSCalculator()
        vector = "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H"
        result = calculator.parse_vector(vector)

        assert result["valid"] is True
        assert result["score"] == 9.8
        assert result["severity"] == "Critical"
        assert result["vector"] == vector

    def test_parse_vector_different_order(self):
        """Test parsing vector with metrics in different order."""
        calculator = CVSSCalculator()
        # Metrics in different order (still valid)
        vector = "CVSS:3.1/C:H/I:H/A:H/AV:N/AC:L/PR:N/UI:N/S:U"
        result = calculator.parse_vector(vector)

        assert result["valid"] is True
        assert result["score"] == 9.8

    def test_parse_vector_without_prefix(self):
        """Test that vector without CVSS:3.1/ prefix fails."""
        calculator = CVSSCalculator()
        vector = "AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H"
        result = calculator.parse_vector(vector)

        assert result["valid"] is False
        assert "must start with 'CVSS:3.1/'" in result["error"]

    def test_parse_vector_invalid_format(self):
        """Test that malformed vector returns error."""
        calculator = CVSSCalculator()
        vector = "CVSS:3.1/AV_N/AC_L"  # Wrong separator
        result = calculator.parse_vector(vector)

        assert result["valid"] is False
        assert result["error"] is not None

    def test_parse_empty_vector(self):
        """Test that empty vector returns error."""
        calculator = CVSSCalculator()
        result = calculator.parse_vector("")

        assert result["valid"] is False
        assert "must start with 'CVSS:3.1/'" in result["error"]

    def test_parse_vector_wrong_version(self):
        """Test that CVSS v3.0 vector returns error."""
        calculator = CVSSCalculator()
        vector = "CVSS:3.0/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H"
        result = calculator.parse_vector(vector)

        assert result["valid"] is False
        assert "must start with 'CVSS:3.1/'" in result["error"]


class TestCVSSCalculatorSeverityRating:
    """Tests for severity rating conversion."""

    def test_score_to_severity_none(self):
        """Test severity rating for score 0.0."""
        calculator = CVSSCalculator()
        assert calculator._score_to_severity(0.0) == "None"

    def test_score_to_severity_low(self):
        """Test severity rating for Low scores (0.1-3.9)."""
        calculator = CVSSCalculator()
        assert calculator._score_to_severity(0.1) == "Low"
        assert calculator._score_to_severity(2.5) == "Low"
        assert calculator._score_to_severity(3.9) == "Low"

    def test_score_to_severity_medium(self):
        """Test severity rating for Medium scores (4.0-6.9)."""
        calculator = CVSSCalculator()
        assert calculator._score_to_severity(4.0) == "Medium"
        assert calculator._score_to_severity(5.5) == "Medium"
        assert calculator._score_to_severity(6.9) == "Medium"

    def test_score_to_severity_high(self):
        """Test severity rating for High scores (7.0-8.9)."""
        calculator = CVSSCalculator()
        assert calculator._score_to_severity(7.0) == "High"
        assert calculator._score_to_severity(8.0) == "High"
        assert calculator._score_to_severity(8.9) == "High"

    def test_score_to_severity_critical(self):
        """Test severity rating for Critical scores (9.0-10.0)."""
        calculator = CVSSCalculator()
        assert calculator._score_to_severity(9.0) == "Critical"
        assert calculator._score_to_severity(9.5) == "Critical"
        assert calculator._score_to_severity(10.0) == "Critical"


class TestCVSSCalculatorRoundup:
    """Tests for CVSS roundup function."""

    def test_roundup_already_one_decimal(self):
        """Test roundup with value already at one decimal."""
        calculator = CVSSCalculator()
        assert calculator._roundup(5.3) == 5.3

    def test_roundup_rounds_up(self):
        """Test that roundup always rounds up."""
        calculator = CVSSCalculator()
        assert calculator._roundup(5.31) == 5.4
        assert calculator._roundup(5.35) == 5.4
        assert calculator._roundup(5.39) == 5.4

    def test_roundup_zero(self):
        """Test roundup with zero."""
        calculator = CVSSCalculator()
        assert calculator._roundup(0.0) == 0.0

    def test_roundup_near_ten(self):
        """Test roundup near maximum score."""
        calculator = CVSSCalculator()
        assert calculator._roundup(9.91) == 10.0
        assert calculator._roundup(9.99) == 10.0

    def test_roundup_small_values(self):
        """Test roundup with small values."""
        calculator = CVSSCalculator()
        assert calculator._roundup(0.01) == 0.1
        assert calculator._roundup(0.11) == 0.2


class TestCVSSCalculatorEdgeCases:
    """Tests for edge cases and boundary conditions."""

    def test_physical_attack_vector(self):
        """Test Physical attack vector (lowest exploitability)."""
        calculator = CVSSCalculator()
        result = calculator.calculate(
            AV="P",  # Physical
            AC="L",
            PR="N",
            UI="N",
            S="U",
            C="H",
            I="H",
            A="H",
        )

        assert result["valid"] is True
        assert result["score"] < 7.0  # Physical should be lower

    def test_high_attack_complexity(self):
        """Test High attack complexity reduces score."""
        calculator = CVSSCalculator()

        result_low = calculator.calculate(
            AV="N", AC="L", PR="N", UI="N", S="U", C="H", I="H", A="H"
        )
        result_high = calculator.calculate(
            AV="N", AC="H", PR="N", UI="N", S="U", C="H", I="H", A="H"
        )

        assert result_high["score"] < result_low["score"]

    def test_user_interaction_required_reduces_score(self):
        """Test that requiring user interaction reduces score."""
        calculator = CVSSCalculator()

        result_none = calculator.calculate(
            AV="N", AC="L", PR="N", UI="N", S="U", C="H", I="H", A="H"
        )
        result_required = calculator.calculate(
            AV="N", AC="L", PR="N", UI="R", S="U", C="H", I="H", A="H"
        )

        assert result_required["score"] < result_none["score"]

    def test_all_metrics_at_minimum(self):
        """Test calculation with all minimum impact values."""
        calculator = CVSSCalculator()
        result = calculator.calculate(
            AV="P",  # Physical (lowest)
            AC="H",  # High complexity
            PR="H",  # High privileges
            UI="R",  # Requires interaction
            S="U",   # Unchanged scope
            C="L",   # Low confidentiality
            I="L",   # Low integrity
            A="L",   # Low availability
        )

        assert result["valid"] is True
        assert result["score"] > 0.0  # Should still have some score
        assert result["severity"] in ["Low", "Medium"]

    def test_mixed_impact_levels(self):
        """Test with mixed impact levels."""
        calculator = CVSSCalculator()
        result = calculator.calculate(
            AV="N",
            AC="L",
            PR="N",
            UI="N",
            S="U",
            C="H",  # High
            I="L",  # Low
            A="N",  # None
        )

        assert result["valid"] is True
        assert result["severity"] == "High"

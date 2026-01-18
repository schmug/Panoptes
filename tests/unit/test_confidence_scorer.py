"""
Unit tests for the ConfidenceScorer class.

These tests verify confidence score calculation, factor validation,
rating conversion, and error handling functionality.
"""

from supervisor.triage.confidence_scorer import (
    ConfidenceScorer,
    ConfidenceFactors,
    CONFIDENCE_WEIGHTS,
    estimate_confidence,
)


class TestConfidenceFactors:
    """Tests for ConfidenceFactors data class."""

    def test_valid_factors(self):
        """Test validation of valid confidence factors."""
        factors = ConfidenceFactors(
            reproduction_success=1.0,
            evidence_quality=1.0,
            llm_certainty=1.0,
            historical_accuracy=1.0,
        )
        is_valid, error = factors.validate()
        assert is_valid is True
        assert error is None

    def test_valid_factors_with_decimals(self):
        """Test validation with decimal values."""
        factors = ConfidenceFactors(
            reproduction_success=0.75,
            evidence_quality=0.5,
            llm_certainty=0.8,
            historical_accuracy=0.3,
        )
        is_valid, error = factors.validate()
        assert is_valid is True
        assert error is None

    def test_valid_factors_at_zero(self):
        """Test validation with all factors at zero."""
        factors = ConfidenceFactors(
            reproduction_success=0.0,
            evidence_quality=0.0,
            llm_certainty=0.0,
            historical_accuracy=0.0,
        )
        is_valid, error = factors.validate()
        assert is_valid is True
        assert error is None

    def test_invalid_reproduction_success_above_range(self):
        """Test validation fails with reproduction_success > 1.0."""
        factors = ConfidenceFactors(
            reproduction_success=1.5,  # Invalid
            evidence_quality=0.5,
            llm_certainty=0.5,
            historical_accuracy=0.5,
        )
        is_valid, error = factors.validate()
        assert is_valid is False
        assert "Invalid reproduction_success" in error
        assert "must be 0.0-1.0" in error

    def test_invalid_reproduction_success_below_range(self):
        """Test validation fails with reproduction_success < 0.0."""
        factors = ConfidenceFactors(
            reproduction_success=-0.1,  # Invalid
            evidence_quality=0.5,
            llm_certainty=0.5,
            historical_accuracy=0.5,
        )
        is_valid, error = factors.validate()
        assert is_valid is False
        assert "Invalid reproduction_success" in error

    def test_invalid_evidence_quality_above_range(self):
        """Test validation fails with evidence_quality > 1.0."""
        factors = ConfidenceFactors(
            reproduction_success=0.5,
            evidence_quality=2.0,  # Invalid
            llm_certainty=0.5,
            historical_accuracy=0.5,
        )
        is_valid, error = factors.validate()
        assert is_valid is False
        assert "Invalid evidence_quality" in error

    def test_invalid_evidence_quality_below_range(self):
        """Test validation fails with evidence_quality < 0.0."""
        factors = ConfidenceFactors(
            reproduction_success=0.5,
            evidence_quality=-0.5,  # Invalid
            llm_certainty=0.5,
            historical_accuracy=0.5,
        )
        is_valid, error = factors.validate()
        assert is_valid is False
        assert "Invalid evidence_quality" in error

    def test_invalid_llm_certainty_above_range(self):
        """Test validation fails with llm_certainty > 1.0."""
        factors = ConfidenceFactors(
            reproduction_success=0.5,
            evidence_quality=0.5,
            llm_certainty=1.1,  # Invalid
            historical_accuracy=0.5,
        )
        is_valid, error = factors.validate()
        assert is_valid is False
        assert "Invalid llm_certainty" in error

    def test_invalid_llm_certainty_below_range(self):
        """Test validation fails with llm_certainty < 0.0."""
        factors = ConfidenceFactors(
            reproduction_success=0.5,
            evidence_quality=0.5,
            llm_certainty=-0.2,  # Invalid
            historical_accuracy=0.5,
        )
        is_valid, error = factors.validate()
        assert is_valid is False
        assert "Invalid llm_certainty" in error

    def test_invalid_historical_accuracy_above_range(self):
        """Test validation fails with historical_accuracy > 1.0."""
        factors = ConfidenceFactors(
            reproduction_success=0.5,
            evidence_quality=0.5,
            llm_certainty=0.5,
            historical_accuracy=1.5,  # Invalid
        )
        is_valid, error = factors.validate()
        assert is_valid is False
        assert "Invalid historical_accuracy" in error

    def test_invalid_historical_accuracy_below_range(self):
        """Test validation fails with historical_accuracy < 0.0."""
        factors = ConfidenceFactors(
            reproduction_success=0.5,
            evidence_quality=0.5,
            llm_certainty=0.5,
            historical_accuracy=-1.0,  # Invalid
        )
        is_valid, error = factors.validate()
        assert is_valid is False
        assert "Invalid historical_accuracy" in error

    def test_invalid_type_string(self):
        """Test validation fails with string instead of float."""
        factors = ConfidenceFactors(
            reproduction_success="high",  # Invalid type
            evidence_quality=0.5,
            llm_certainty=0.5,
            historical_accuracy=0.5,
        )
        is_valid, error = factors.validate()
        assert is_valid is False
        assert "Invalid type for reproduction_success" in error
        assert "expected float" in error

    def test_invalid_type_none(self):
        """Test validation fails with None value."""
        factors = ConfidenceFactors(
            reproduction_success=0.5,
            evidence_quality=None,  # Invalid type
            llm_certainty=0.5,
            historical_accuracy=0.5,
        )
        is_valid, error = factors.validate()
        assert is_valid is False
        assert "Invalid type for evidence_quality" in error

    def test_integer_values_accepted(self):
        """Test that integer values are accepted (treated as floats)."""
        factors = ConfidenceFactors(
            reproduction_success=1,  # Integer
            evidence_quality=0,  # Integer
            llm_certainty=1,  # Integer
            historical_accuracy=0,  # Integer
        )
        is_valid, error = factors.validate()
        assert is_valid is True
        assert error is None


class TestConfidenceScorerInit:
    """Tests for ConfidenceScorer initialization."""

    def test_initialization(self):
        """Test scorer initialization."""
        scorer = ConfidenceScorer()
        assert scorer is not None


class TestConfidenceScorerScoreCalculation:
    """Tests for confidence score calculation with various factor combinations."""

    def test_maximum_confidence(self):
        """Test Very High confidence: All factors at maximum."""
        scorer = ConfidenceScorer()
        result = scorer.calculate(
            reproduction_success=1.0,
            evidence_quality=1.0,
            llm_certainty=1.0,
            historical_accuracy=1.0,
        )

        assert result["valid"] is True
        assert result["error"] is None
        assert result["score"] == 1.0
        assert result["rating"] == "Very High"
        assert result["factors"]["reproduction_success"] == 1.0
        assert result["factors"]["evidence_quality"] == 1.0
        assert result["factors"]["llm_certainty"] == 1.0
        assert result["factors"]["historical_accuracy"] == 1.0

    def test_minimum_confidence(self):
        """Test Very Low confidence: All factors at minimum."""
        scorer = ConfidenceScorer()
        result = scorer.calculate(
            reproduction_success=0.0,
            evidence_quality=0.0,
            llm_certainty=0.0,
            historical_accuracy=0.0,
        )

        assert result["valid"] is True
        assert result["error"] is None
        assert result["score"] == 0.0
        assert result["rating"] == "Very Low"

    def test_high_confidence_reproduced_vulnerability(self):
        """Test High confidence: Reproduced with strong evidence."""
        scorer = ConfidenceScorer()
        result = scorer.calculate(
            reproduction_success=1.0,  # Fully reproduced
            evidence_quality=0.9,  # Strong evidence
            llm_certainty=0.8,  # High certainty
            historical_accuracy=0.5,  # Novel pattern
        )

        assert result["valid"] is True
        assert result["score"] >= 0.80
        assert result["rating"] in ["High", "Very High"]

    def test_medium_confidence_partial_reproduction(self):
        """Test Medium confidence: Partial reproduction."""
        scorer = ConfidenceScorer()
        result = scorer.calculate(
            reproduction_success=0.5,  # Partial success
            evidence_quality=0.5,  # Moderate evidence
            llm_certainty=0.5,  # Moderate certainty
            historical_accuracy=0.5,  # Similar pattern
        )

        assert result["valid"] is True
        assert result["score"] == 0.5
        assert result["rating"] == "Medium"

    def test_low_confidence_no_reproduction(self):
        """Test Low confidence: No reproduction, weak evidence."""
        scorer = ConfidenceScorer()
        result = scorer.calculate(
            reproduction_success=0.0,  # Failed to reproduce
            evidence_quality=0.3,  # Weak evidence
            llm_certainty=0.4,  # Low certainty
            historical_accuracy=0.2,  # Unknown pattern
        )

        assert result["valid"] is True
        assert result["score"] < 0.40
        assert result["rating"] in ["Very Low", "Low"]

    def test_weighted_calculation_reproduction_most_important(self):
        """Test that reproduction_success has the highest weight (0.40)."""
        scorer = ConfidenceScorer()

        # High reproduction, low others
        result_high_repro = scorer.calculate(
            reproduction_success=1.0,
            evidence_quality=0.0,
            llm_certainty=0.0,
            historical_accuracy=0.0,
        )

        # Low reproduction, high others
        result_low_repro = scorer.calculate(
            reproduction_success=0.0,
            evidence_quality=1.0,
            llm_certainty=1.0,
            historical_accuracy=1.0,
        )

        # Reproduction weight (0.40) > sum of others without repro (0.60)
        assert result_high_repro["score"] == 0.40
        assert result_low_repro["score"] == 0.60
        assert result_low_repro["score"] > result_high_repro["score"]

    def test_breakdown_calculation(self):
        """Test that breakdown shows individual weighted contributions."""
        scorer = ConfidenceScorer()
        result = scorer.calculate(
            reproduction_success=1.0,
            evidence_quality=1.0,
            llm_certainty=0.5,
            historical_accuracy=0.0,
        )

        breakdown = result["breakdown"]
        assert (
            breakdown["reproduction_success"]
            == 1.0 * CONFIDENCE_WEIGHTS["reproduction_success"]
        )
        assert (
            breakdown["evidence_quality"]
            == 1.0 * CONFIDENCE_WEIGHTS["evidence_quality"]
        )
        assert breakdown["llm_certainty"] == 0.5 * CONFIDENCE_WEIGHTS["llm_certainty"]
        assert (
            breakdown["historical_accuracy"]
            == 0.0 * CONFIDENCE_WEIGHTS["historical_accuracy"]
        )

        # Sum of breakdown should equal total score
        assert sum(breakdown.values()) == result["score"]

    def test_score_clamped_to_valid_range(self):
        """Test that score is always in range [0.0, 1.0]."""
        scorer = ConfidenceScorer()

        # Test various combinations
        test_cases = [
            (0.0, 0.0, 0.0, 0.0),
            (1.0, 1.0, 1.0, 1.0),
            (0.5, 0.5, 0.5, 0.5),
            (0.2, 0.8, 0.3, 0.7),
            (0.9, 0.1, 0.4, 0.6),
        ]

        for repro, evidence, llm, historical in test_cases:
            result = scorer.calculate(repro, evidence, llm, historical)
            assert 0.0 <= result["score"] <= 1.0


class TestConfidenceScorerInvalidInput:
    """Tests for error handling with invalid input."""

    def test_invalid_reproduction_success_returns_error(self):
        """Test that invalid reproduction_success returns error result."""
        scorer = ConfidenceScorer()
        result = scorer.calculate(
            reproduction_success=1.5,  # Invalid
            evidence_quality=0.5,
            llm_certainty=0.5,
            historical_accuracy=0.5,
        )

        assert result["valid"] is False
        assert result["error"] is not None
        assert "Invalid reproduction_success" in result["error"]
        assert result["score"] == 0.0
        assert result["rating"] == "Invalid"
        assert result["factors"] == {}
        assert result["breakdown"] == {}

    def test_invalid_evidence_quality_returns_error(self):
        """Test that invalid evidence_quality returns error result."""
        scorer = ConfidenceScorer()
        result = scorer.calculate(
            reproduction_success=0.5,
            evidence_quality=-0.1,  # Invalid
            llm_certainty=0.5,
            historical_accuracy=0.5,
        )

        assert result["valid"] is False
        assert result["error"] is not None
        assert "Invalid evidence_quality" in result["error"]

    def test_invalid_llm_certainty_returns_error(self):
        """Test that invalid llm_certainty returns error result."""
        scorer = ConfidenceScorer()
        result = scorer.calculate(
            reproduction_success=0.5,
            evidence_quality=0.5,
            llm_certainty=2.0,  # Invalid
            historical_accuracy=0.5,
        )

        assert result["valid"] is False
        assert result["error"] is not None
        assert "Invalid llm_certainty" in result["error"]

    def test_invalid_historical_accuracy_returns_error(self):
        """Test that invalid historical_accuracy returns error result."""
        scorer = ConfidenceScorer()
        result = scorer.calculate(
            reproduction_success=0.5,
            evidence_quality=0.5,
            llm_certainty=0.5,
            historical_accuracy=-0.5,  # Invalid
        )

        assert result["valid"] is False
        assert result["error"] is not None
        assert "Invalid historical_accuracy" in result["error"]

    def test_invalid_type_returns_error(self):
        """Test that invalid type returns error result."""
        scorer = ConfidenceScorer()
        result = scorer.calculate(
            reproduction_success="high",  # Invalid type
            evidence_quality=0.5,
            llm_certainty=0.5,
            historical_accuracy=0.5,
        )

        assert result["valid"] is False
        assert result["error"] is not None
        assert "Invalid type" in result["error"]

    def test_multiple_invalid_factors_first_error(self):
        """Test that first invalid factor is reported."""
        scorer = ConfidenceScorer()
        result = scorer.calculate(
            reproduction_success=1.5,  # Invalid
            evidence_quality=2.0,  # Also invalid
            llm_certainty=0.5,
            historical_accuracy=0.5,
        )

        assert result["valid"] is False
        assert result["error"] is not None


class TestConfidenceScorerDictInput:
    """Tests for calculate_from_dict method."""

    def test_calculate_from_valid_dict(self):
        """Test calculation from valid factors dictionary."""
        scorer = ConfidenceScorer()
        factors = {
            "reproduction_success": 1.0,
            "evidence_quality": 0.8,
            "llm_certainty": 0.9,
            "historical_accuracy": 0.7,
        }
        result = scorer.calculate_from_dict(factors)

        assert result["valid"] is True
        assert result["score"] > 0.80
        assert result["rating"] in ["High", "Very High"]

    def test_calculate_from_dict_missing_keys_defaults_to_zero(self):
        """Test that missing keys default to 0.0."""
        scorer = ConfidenceScorer()
        factors = {
            "reproduction_success": 1.0,
            # Other keys missing
        }
        result = scorer.calculate_from_dict(factors)

        # Should use 0.0 for missing values
        assert result["valid"] is True
        assert result["factors"]["reproduction_success"] == 1.0
        assert result["factors"]["evidence_quality"] == 0.0
        assert result["factors"]["llm_certainty"] == 0.0
        assert result["factors"]["historical_accuracy"] == 0.0

    def test_calculate_from_dict_with_extra_keys(self):
        """Test that extra keys are ignored."""
        scorer = ConfidenceScorer()
        factors = {
            "reproduction_success": 1.0,
            "evidence_quality": 1.0,
            "llm_certainty": 1.0,
            "historical_accuracy": 1.0,
            "extra_key": "ignored",
            "another_extra": 999,
        }
        result = scorer.calculate_from_dict(factors)

        assert result["valid"] is True
        assert result["score"] == 1.0

    def test_calculate_from_empty_dict(self):
        """Test that empty dict uses all zeros."""
        scorer = ConfidenceScorer()
        result = scorer.calculate_from_dict({})

        assert result["valid"] is True
        assert result["score"] == 0.0
        assert result["rating"] == "Very Low"

    def test_calculate_from_dict_with_invalid_value(self):
        """Test that invalid value in dict returns error."""
        scorer = ConfidenceScorer()
        factors = {
            "reproduction_success": 2.0,  # Invalid
            "evidence_quality": 0.5,
            "llm_certainty": 0.5,
            "historical_accuracy": 0.5,
        }
        result = scorer.calculate_from_dict(factors)

        assert result["valid"] is False
        assert result["error"] is not None


class TestConfidenceScorerRating:
    """Tests for score to rating conversion."""

    def test_rating_very_low(self):
        """Test Very Low rating (0.00-0.20)."""
        scorer = ConfidenceScorer()
        assert scorer._score_to_rating(0.00) == "Very Low"
        assert scorer._score_to_rating(0.10) == "Very Low"
        assert scorer._score_to_rating(0.19) == "Very Low"

    def test_rating_low(self):
        """Test Low rating (0.20-0.40)."""
        scorer = ConfidenceScorer()
        assert scorer._score_to_rating(0.20) == "Low"
        assert scorer._score_to_rating(0.30) == "Low"
        assert scorer._score_to_rating(0.39) == "Low"

    def test_rating_medium(self):
        """Test Medium rating (0.40-0.60)."""
        scorer = ConfidenceScorer()
        assert scorer._score_to_rating(0.40) == "Medium"
        assert scorer._score_to_rating(0.50) == "Medium"
        assert scorer._score_to_rating(0.59) == "Medium"

    def test_rating_high(self):
        """Test High rating (0.60-0.80)."""
        scorer = ConfidenceScorer()
        assert scorer._score_to_rating(0.60) == "High"
        assert scorer._score_to_rating(0.70) == "High"
        assert scorer._score_to_rating(0.79) == "High"

    def test_rating_very_high(self):
        """Test Very High rating (0.80-1.00)."""
        scorer = ConfidenceScorer()
        assert scorer._score_to_rating(0.80) == "Very High"
        assert scorer._score_to_rating(0.90) == "Very High"
        assert scorer._score_to_rating(1.00) == "Very High"

    def test_rating_boundary_values(self):
        """Test exact boundary values."""
        scorer = ConfidenceScorer()
        # Test boundaries
        assert scorer._score_to_rating(0.20) == "Low"
        assert scorer._score_to_rating(0.40) == "Medium"
        assert scorer._score_to_rating(0.60) == "High"
        assert scorer._score_to_rating(0.80) == "Very High"


class TestEstimateConfidenceHelper:
    """Tests for estimate_confidence helper function."""

    def test_all_flags_true(self):
        """Test maximum confidence with all flags true."""
        score = estimate_confidence(
            reproduced=True,
            has_evidence=True,
            llm_certain=True,
            known_pattern=True,
        )
        assert score == 1.0

    def test_all_flags_false(self):
        """Test lower confidence with all flags false."""
        score = estimate_confidence(
            reproduced=False,
            has_evidence=False,
            llm_certain=False,
            known_pattern=False,
        )
        # Should be > 0 due to defaults (0.3 evidence, 0.5 certainty/historical)
        assert 0.0 < score < 0.5

    def test_only_reproduced(self):
        """Test confidence with only reproduction success."""
        score = estimate_confidence(
            reproduced=True,
            has_evidence=False,
            llm_certain=False,
            known_pattern=False,
        )
        # Reproduction weight is 0.40, plus defaults for other factors
        assert score > 0.40

    def test_no_reproduction_but_strong_evidence(self):
        """Test confidence without reproduction but strong evidence."""
        score = estimate_confidence(
            reproduced=False,
            has_evidence=True,
            llm_certain=True,
            known_pattern=True,
        )
        # Missing 0.40 weight from reproduction
        assert score < 0.70

    def test_partial_flags(self):
        """Test with mixed flag values."""
        score_high = estimate_confidence(
            reproduced=True,
            has_evidence=True,
            llm_certain=False,
            known_pattern=False,
        )
        score_low = estimate_confidence(
            reproduced=False,
            has_evidence=False,
            llm_certain=True,
            known_pattern=True,
        )
        # High score should be greater due to reproduction weight
        assert score_high > score_low

    def test_returns_float_in_valid_range(self):
        """Test that estimate always returns valid score."""
        test_cases = [
            (True, True, True, True),
            (False, False, False, False),
            (True, False, True, False),
            (False, True, False, True),
        ]
        for reproduced, evidence, certain, pattern in test_cases:
            score = estimate_confidence(reproduced, evidence, certain, pattern)
            assert isinstance(score, float)
            assert 0.0 <= score <= 1.0


class TestConfidenceWeights:
    """Tests for confidence weight constants."""

    def test_weights_sum_to_one(self):
        """Test that all weights sum to 1.0."""
        total = sum(CONFIDENCE_WEIGHTS.values())
        assert abs(total - 1.0) < 0.0001  # Allow for floating point precision

    def test_reproduction_is_highest_weight(self):
        """Test that reproduction_success has the highest weight."""
        repro_weight = CONFIDENCE_WEIGHTS["reproduction_success"]
        for key, weight in CONFIDENCE_WEIGHTS.items():
            if key != "reproduction_success":
                assert repro_weight > weight

    def test_all_weights_positive(self):
        """Test that all weights are positive."""
        for weight in CONFIDENCE_WEIGHTS.values():
            assert weight > 0.0

    def test_weight_values(self):
        """Test expected weight values."""
        assert CONFIDENCE_WEIGHTS["reproduction_success"] == 0.40
        assert CONFIDENCE_WEIGHTS["evidence_quality"] == 0.25
        assert CONFIDENCE_WEIGHTS["llm_certainty"] == 0.20
        assert CONFIDENCE_WEIGHTS["historical_accuracy"] == 0.15


class TestConfidenceScorerEdgeCases:
    """Tests for edge cases and boundary conditions."""

    def test_extremely_small_positive_values(self):
        """Test with very small positive values."""
        scorer = ConfidenceScorer()
        result = scorer.calculate(
            reproduction_success=0.001,
            evidence_quality=0.001,
            llm_certainty=0.001,
            historical_accuracy=0.001,
        )
        assert result["valid"] is True
        assert result["score"] > 0.0
        assert result["score"] < 0.01

    def test_values_at_exact_boundaries(self):
        """Test with values at exact 0.0 and 1.0."""
        scorer = ConfidenceScorer()
        result = scorer.calculate(
            reproduction_success=0.0,
            evidence_quality=1.0,
            llm_certainty=0.0,
            historical_accuracy=1.0,
        )
        assert result["valid"] is True
        expected = (0.0 * 0.40) + (1.0 * 0.25) + (0.0 * 0.20) + (1.0 * 0.15)
        assert result["score"] == expected

    def test_rating_transitions(self):
        """Test ratings at transition points."""
        scorer = ConfidenceScorer()

        # Just below transition
        result1 = scorer.calculate(0.5, 0.5, 0.5, 0.5)
        assert result1["rating"] == "Medium"

        # Just above transition
        result2 = scorer.calculate(0.65, 0.65, 0.65, 0.65)
        assert result2["rating"] == "High"

    def test_integer_inputs(self):
        """Test that integer inputs work correctly."""
        scorer = ConfidenceScorer()
        result = scorer.calculate(
            reproduction_success=1,  # Integer
            evidence_quality=0,  # Integer
            llm_certainty=1,  # Integer
            historical_accuracy=0,  # Integer
        )
        assert result["valid"] is True
        expected = (1 * 0.40) + (0 * 0.25) + (1 * 0.20) + (0 * 0.15)
        assert result["score"] == expected

    def test_mixed_integer_and_float(self):
        """Test with mixed integer and float values."""
        scorer = ConfidenceScorer()
        result = scorer.calculate(
            reproduction_success=1,  # Integer
            evidence_quality=0.5,  # Float
            llm_certainty=1,  # Integer
            historical_accuracy=0.25,  # Float
        )
        assert result["valid"] is True
        expected = (1 * 0.40) + (0.5 * 0.25) + (1 * 0.20) + (0.25 * 0.15)
        assert abs(result["score"] - expected) < 0.0001

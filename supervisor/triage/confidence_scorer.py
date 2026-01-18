#!/usr/bin/env python3
"""
AI Confidence Scorer for Triage Findings.

Calculates confidence scores (0.0-1.0) for vulnerability findings based on:
- Reproduction success rate
- Evidence quality (logs, screenshots, payloads)
- LLM certainty in assessment
- Historical accuracy (matches known patterns)
"""

import logging
from typing import Dict, Any, Optional
from dataclasses import dataclass


# Confidence factor weights (sum to 1.0)
CONFIDENCE_WEIGHTS = {
    "reproduction_success": 0.40,  # Did the exploit work? (most important)
    "evidence_quality": 0.25,  # How strong is the evidence?
    "llm_certainty": 0.20,  # How confident was the LLM?
    "historical_accuracy": 0.15,  # Matches known patterns?
}


@dataclass
class ConfidenceFactors:
    """Individual confidence factors (each 0.0-1.0)."""

    reproduction_success: float  # 0.0 = failed, 0.5 = partial, 1.0 = full success
    evidence_quality: (
        float  # 0.0 = none, 0.5 = logs only, 1.0 = logs + screenshots + payload
    )
    llm_certainty: float  # 0.0 = uncertain, 0.5 = moderate, 1.0 = certain
    historical_accuracy: float  # 0.0 = novel/unknown, 0.5 = similar, 1.0 = exact match

    def validate(self) -> tuple[bool, Optional[str]]:
        """Validate that all factors are in valid range [0.0, 1.0]."""
        factors = {
            "reproduction_success": self.reproduction_success,
            "evidence_quality": self.evidence_quality,
            "llm_certainty": self.llm_certainty,
            "historical_accuracy": self.historical_accuracy,
        }

        for name, value in factors.items():
            if not isinstance(value, (int, float)):
                return (
                    False,
                    f"Invalid type for {name}: {type(value).__name__} (expected float)",
                )
            if not 0.0 <= value <= 1.0:
                return False, f"Invalid {name}: {value} (must be 0.0-1.0)"

        return True, None


class ConfidenceScorer:
    """AI Confidence Scorer for vulnerability findings."""

    def __init__(self):
        """Initialize the confidence scorer."""
        logging.debug("🎯 Initialized ConfidenceScorer")

    def calculate(
        self,
        reproduction_success: float,
        evidence_quality: float,
        llm_certainty: float,
        historical_accuracy: float,
    ) -> Dict[str, Any]:
        """
        Calculate confidence score from individual factors.

        Args:
            reproduction_success: Did the exploit work? (0.0-1.0)
            evidence_quality: How strong is the evidence? (0.0-1.0)
            llm_certainty: How confident was the LLM? (0.0-1.0)
            historical_accuracy: Matches known patterns? (0.0-1.0)

        Returns:
            Dict with:
                - score: float (0.0-1.0)
                - rating: str (Very Low/Low/Medium/High/Very High)
                - factors: dict of individual factor scores
                - breakdown: dict of weighted contributions
                - valid: bool
                - error: Optional[str]
        """
        # Create factors object
        factors = ConfidenceFactors(
            reproduction_success=reproduction_success,
            evidence_quality=evidence_quality,
            llm_certainty=llm_certainty,
            historical_accuracy=historical_accuracy,
        )

        # Validate factors
        is_valid, error_msg = factors.validate()
        if not is_valid:
            logging.error(f"❌ Confidence validation failed: {error_msg}")
            return {
                "score": 0.0,
                "rating": "Invalid",
                "factors": {},
                "breakdown": {},
                "valid": False,
                "error": error_msg,
            }

        # Calculate weighted score
        score = self._calculate_score(factors)
        rating = self._score_to_rating(score)
        breakdown = self._calculate_breakdown(factors)

        logging.info(f"🎯 Calculated confidence: {score:.2f} ({rating})")

        return {
            "score": score,
            "rating": rating,
            "factors": {
                "reproduction_success": factors.reproduction_success,
                "evidence_quality": factors.evidence_quality,
                "llm_certainty": factors.llm_certainty,
                "historical_accuracy": factors.historical_accuracy,
            },
            "breakdown": breakdown,
            "valid": True,
            "error": None,
        }

    def _calculate_score(self, factors: ConfidenceFactors) -> float:
        """
        Calculate weighted confidence score.

        Formula: score = Σ(factor × weight) for all factors
        """
        score = (
            factors.reproduction_success * CONFIDENCE_WEIGHTS["reproduction_success"]
            + factors.evidence_quality * CONFIDENCE_WEIGHTS["evidence_quality"]
            + factors.llm_certainty * CONFIDENCE_WEIGHTS["llm_certainty"]
            + factors.historical_accuracy * CONFIDENCE_WEIGHTS["historical_accuracy"]
        )

        # Ensure result is in valid range [0.0, 1.0]
        return max(0.0, min(1.0, score))

    def _calculate_breakdown(self, factors: ConfidenceFactors) -> Dict[str, float]:
        """Calculate individual weighted contributions."""
        return {
            "reproduction_success": factors.reproduction_success
            * CONFIDENCE_WEIGHTS["reproduction_success"],
            "evidence_quality": factors.evidence_quality
            * CONFIDENCE_WEIGHTS["evidence_quality"],
            "llm_certainty": factors.llm_certainty
            * CONFIDENCE_WEIGHTS["llm_certainty"],
            "historical_accuracy": factors.historical_accuracy
            * CONFIDENCE_WEIGHTS["historical_accuracy"],
        }

    def _score_to_rating(self, score: float) -> str:
        """
        Convert confidence score to human-readable rating.

        Ratings:
        - 0.00-0.20: Very Low
        - 0.20-0.40: Low
        - 0.40-0.60: Medium
        - 0.60-0.80: High
        - 0.80-1.00: Very High
        """
        if score >= 0.80:
            return "Very High"
        elif score >= 0.60:
            return "High"
        elif score >= 0.40:
            return "Medium"
        elif score >= 0.20:
            return "Low"
        else:
            return "Very Low"

    def calculate_from_dict(self, factors: Dict[str, float]) -> Dict[str, Any]:
        """
        Calculate confidence from a dictionary of factors.

        Args:
            factors: Dict with keys: reproduction_success, evidence_quality, llm_certainty, historical_accuracy

        Returns:
            Same as calculate()
        """
        try:
            return self.calculate(
                reproduction_success=factors.get("reproduction_success", 0.0),
                evidence_quality=factors.get("evidence_quality", 0.0),
                llm_certainty=factors.get("llm_certainty", 0.0),
                historical_accuracy=factors.get("historical_accuracy", 0.0),
            )
        except Exception as e:
            logging.error(f"❌ Error calculating confidence from dict: {e}")
            return {
                "score": 0.0,
                "rating": "Invalid",
                "factors": {},
                "breakdown": {},
                "valid": False,
                "error": str(e),
            }


# Helper function for quick confidence estimation
def estimate_confidence(
    reproduced: bool = False,
    has_evidence: bool = False,
    llm_certain: bool = False,
    known_pattern: bool = False,
) -> float:
    """
    Quick confidence estimation from boolean flags.

    Args:
        reproduced: Was the vulnerability successfully reproduced?
        has_evidence: Is there strong evidence (logs, screenshots)?
        llm_certain: Was the LLM confident in its assessment?
        known_pattern: Does this match a known vulnerability pattern?

    Returns:
        Confidence score (0.0-1.0)
    """
    scorer = ConfidenceScorer()
    result = scorer.calculate(
        reproduction_success=1.0 if reproduced else 0.0,
        evidence_quality=1.0 if has_evidence else 0.3,  # Some basic evidence assumed
        llm_certainty=1.0 if llm_certain else 0.5,  # Moderate certainty default
        historical_accuracy=1.0 if known_pattern else 0.5,  # Novel patterns still valid
    )
    return result["score"]

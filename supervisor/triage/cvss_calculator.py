#!/usr/bin/env python3
"""
CVSS v3.1 Base Score Calculator.

Implements the official CVSS v3.1 specification for calculating vulnerability severity scores.
Reference: https://www.first.org/cvss/v3.1/specification-document
"""

import logging
from typing import Dict, Any, Optional
from dataclasses import dataclass


# CVSS v3.1 Metric Values and Weights
AV_METRICS: dict[str, float] = {  # Attack Vector
    "N": 0.85,  # Network
    "A": 0.62,  # Adjacent
    "L": 0.55,  # Local
    "P": 0.20,  # Physical
}
AC_METRICS: dict[str, float] = {  # Attack Complexity
    "L": 0.77,  # Low
    "H": 0.44,  # High
}
PR_METRICS: dict[str, dict[str, float]] = {  # Privileges Required (depends on Scope)
    "N": {"U": 0.85, "C": 0.85},  # None
    "L": {"U": 0.62, "C": 0.68},  # Low
    "H": {"U": 0.27, "C": 0.50},  # High
}
UI_METRICS: dict[str, float] = {  # User Interaction
    "N": 0.85,  # None
    "R": 0.62,  # Required
}
S_METRICS: dict[str, bool] = {  # Scope
    "U": False,  # Unchanged
    "C": True,  # Changed
}
C_METRICS: dict[str, float] = {  # Confidentiality Impact
    "H": 0.56,  # High
    "L": 0.22,  # Low
    "N": 0.00,  # None
}
I_METRICS: dict[str, float] = {  # Integrity Impact
    "H": 0.56,  # High
    "L": 0.22,  # Low
    "N": 0.00,  # None
}
A_METRICS: dict[str, float] = {  # Availability Impact
    "H": 0.56,  # High
    "L": 0.22,  # Low
    "N": 0.00,  # None
}

CVSS_METRICS: Dict[str, Any] = {
    "AV": AV_METRICS,
    "AC": AC_METRICS,
    "PR": PR_METRICS,
    "UI": UI_METRICS,
    "S": S_METRICS,
    "C": C_METRICS,
    "I": I_METRICS,
    "A": A_METRICS,
}


@dataclass
class CVSSMetrics:
    """CVSS v3.1 Base Metrics."""

    AV: str  # Attack Vector: N, A, L, P
    AC: str  # Attack Complexity: L, H
    PR: str  # Privileges Required: N, L, H
    UI: str  # User Interaction: N, R
    S: str  # Scope: U, C
    C: str  # Confidentiality Impact: N, L, H
    I: str  # Integrity Impact: N, L, H  # noqa: E741
    A: str  # Availability Impact: N, L, H

    def validate(self) -> tuple[bool, Optional[str]]:
        """Validate metric values."""
        validations = [
            (self.AV in AV_METRICS, f"Invalid Attack Vector: {self.AV}"),
            (self.AC in AC_METRICS, f"Invalid Attack Complexity: {self.AC}"),
            (self.PR in PR_METRICS, f"Invalid Privileges Required: {self.PR}"),
            (self.UI in UI_METRICS, f"Invalid User Interaction: {self.UI}"),
            (self.S in S_METRICS, f"Invalid Scope: {self.S}"),
            (self.C in C_METRICS, f"Invalid Confidentiality: {self.C}"),
            (self.I in I_METRICS, f"Invalid Integrity: {self.I}"),
            (self.A in A_METRICS, f"Invalid Availability: {self.A}"),
        ]

        for is_valid, error_msg in validations:
            if not is_valid:
                return False, error_msg

        return True, None

    def to_vector(self) -> str:
        """Generate CVSS v3.1 vector string."""
        return f"CVSS:3.1/AV:{self.AV}/AC:{self.AC}/PR:{self.PR}/UI:{self.UI}/S:{self.S}/C:{self.C}/I:{self.I}/A:{self.A}"


class CVSSCalculator:
    """CVSS v3.1 Base Score Calculator."""

    def __init__(self):
        """Initialize the CVSS calculator."""
        logging.debug("🧮 Initialized CVSSCalculator")

    def calculate(
        self,
        AV: str,
        AC: str,
        PR: str,
        UI: str,
        S: str,
        C: str,
        I: str,  # noqa: E741
        A: str,
    ) -> Dict[str, Any]:
        """
        Calculate CVSS v3.1 base score from metrics.

        Args:
            AV: Attack Vector (N/A/L/P)
            AC: Attack Complexity (L/H)
            PR: Privileges Required (N/L/H)
            UI: User Interaction (N/R)
            S: Scope (U/C)
            C: Confidentiality Impact (N/L/H)
            I: Integrity Impact (N/L/H)
            A: Availability Impact (N/L/H)

        Returns:
            Dict with:
                - score: float (0.0-10.0)
                - vector: str (CVSS vector string)
                - severity: str (None/Low/Medium/High/Critical)
                - valid: bool
                - error: Optional[str]
        """
        # Create metrics object
        metrics = CVSSMetrics(
            AV=AV.upper(),
            AC=AC.upper(),
            PR=PR.upper(),
            UI=UI.upper(),
            S=S.upper(),
            C=C.upper(),
            I=I.upper(),
            A=A.upper(),
        )

        # Validate metrics
        is_valid, error_msg = metrics.validate()
        if not is_valid:
            logging.error(f"❌ CVSS validation failed: {error_msg}")
            return {
                "score": 0.0,
                "vector": "",
                "severity": "None",
                "valid": False,
                "error": error_msg,
            }

        # Calculate score using official CVSS v3.1 formula
        score = self._calculate_base_score(metrics)
        vector = metrics.to_vector()
        severity = self._score_to_severity(score)

        logging.info(f"🧮 Calculated CVSS: {score:.1f} ({severity}) - {vector}")

        return {
            "score": score,
            "vector": vector,
            "severity": severity,
            "valid": True,
            "error": None,
        }

    def _calculate_base_score(self, metrics: CVSSMetrics) -> float:
        """
        Calculate CVSS v3.1 base score using official formula.

        Formula:
        - If Impact <= 0: Base Score = 0
        - If Scope Unchanged: Base Score = Roundup(Minimum[(Impact + Exploitability), 10])
        - If Scope Changed: Base Score = Roundup(Minimum[1.08 × (Impact + Exploitability), 10])

        Where:
        - Impact = ISS for Scope Unchanged, or 7.52 × (ISS - 0.029) - 3.25 × (ISS - 0.02)^15 for Scope Changed
        - ISS = 1 - [(1 - C) × (1 - I) × (1 - A)]
        - Exploitability = 8.22 × AV × AC × PR × UI
        """
        # Get metric weights
        av_weight = AV_METRICS[metrics.AV]
        ac_weight = AC_METRICS[metrics.AC]
        pr_weight = PR_METRICS[metrics.PR][metrics.S]  # PR depends on Scope
        ui_weight = UI_METRICS[metrics.UI]
        scope_changed = S_METRICS[metrics.S]
        c_weight = C_METRICS[metrics.C]
        i_weight = I_METRICS[metrics.I]
        a_weight = A_METRICS[metrics.A]

        # Calculate Impact Sub Score (ISS)
        iss = 1 - ((1 - c_weight) * (1 - i_weight) * (1 - a_weight))

        # Calculate Impact based on Scope
        if iss <= 0:
            return 0.0

        if scope_changed:
            # Scope Changed formula
            impact = 7.52 * (iss - 0.029) - 3.25 * ((iss - 0.02) ** 15)
        else:
            # Scope Unchanged formula
            impact = 6.42 * iss

        # Calculate Exploitability Sub Score
        exploitability = 8.22 * av_weight * ac_weight * pr_weight * ui_weight

        # Calculate Base Score
        if scope_changed:
            base_score = min(1.08 * (impact + exploitability), 10.0)
        else:
            base_score = min(impact + exploitability, 10.0)

        # Round up to 1 decimal place (CVSS requirement)
        return self._roundup(base_score)

    def _roundup(self, value: float) -> float:
        """
        Round up to 1 decimal place as per CVSS specification.

        CVSS uses ceiling function at 1 decimal precision.
        """
        import math

        return math.ceil(value * 10) / 10

    def _score_to_severity(self, score: float) -> str:
        """Convert CVSS score to severity rating."""
        if score == 0.0:
            return "None"
        elif score < 4.0:
            return "Low"
        elif score < 7.0:
            return "Medium"
        elif score < 9.0:
            return "High"
        else:
            return "Critical"

    def calculate_from_dict(self, metrics: Dict[str, str]) -> Dict[str, Any]:
        """
        Calculate CVSS score from a dictionary of metrics.

        Args:
            metrics: Dict with keys AV, AC, PR, UI, S, C, I, A

        Returns:
            Same as calculate()
        """
        required_keys = ["AV", "AC", "PR", "UI", "S", "C", "I", "A"]
        missing_keys = [key for key in required_keys if key not in metrics]

        if missing_keys:
            error_msg = f"Missing required metrics: {', '.join(missing_keys)}"
            logging.error(f"❌ {error_msg}")
            return {
                "score": 0.0,
                "vector": "",
                "severity": "None",
                "valid": False,
                "error": error_msg,
            }

        return self.calculate(
            AV=metrics["AV"],
            AC=metrics["AC"],
            PR=metrics["PR"],
            UI=metrics["UI"],
            S=metrics["S"],
            C=metrics["C"],
            I=metrics["I"],
            A=metrics["A"],
        )

    def parse_vector(self, vector: str) -> Dict[str, Any]:
        """
        Parse a CVSS v3.1 vector string and calculate score.

        Args:
            vector: CVSS vector string (e.g., "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H")

        Returns:
            Same as calculate(), or error if invalid vector
        """
        if not vector.startswith("CVSS:3.1/"):
            error_msg = "Invalid CVSS v3.1 vector: must start with 'CVSS:3.1/'"
            logging.error(f"❌ {error_msg}")
            return {
                "score": 0.0,
                "vector": "",
                "severity": "None",
                "valid": False,
                "error": error_msg,
            }

        # Parse metrics from vector
        try:
            metrics = {}
            parts = vector.split("/")[1:]  # Skip "CVSS:3.1"

            for part in parts:
                key, value = part.split(":")
                metrics[key] = value

            return self.calculate_from_dict(metrics)

        except (ValueError, IndexError) as e:
            error_msg = f"Failed to parse CVSS vector: {e}"
            logging.error(f"❌ {error_msg}")
            return {
                "score": 0.0,
                "vector": "",
                "severity": "None",
                "valid": False,
                "error": error_msg,
            }

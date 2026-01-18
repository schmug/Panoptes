#!/usr/bin/env python3
"""
Validation rules engine for triage - YAML-based per-vulnerability-type validation configuration.
"""

import logging
import yaml  # type: ignore[import-untyped]
from pathlib import Path
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field


@dataclass
class ValidationRule:
    """A single validation rule for a vulnerability type."""

    vuln_type: str
    required_evidence: List[str] = field(default_factory=list)
    forbidden_patterns: List[str] = field(default_factory=list)
    minimum_severity: str = "low"
    require_reproduction: bool = True
    auto_reject_conditions: List[str] = field(default_factory=list)
    custom_checks: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, vuln_type: str, data: Dict[str, Any]) -> "ValidationRule":
        """Create a ValidationRule from a dictionary."""
        return cls(
            vuln_type=vuln_type,
            required_evidence=data.get("required_evidence", []),
            forbidden_patterns=data.get("forbidden_patterns", []),
            minimum_severity=data.get("minimum_severity", "low"),
            require_reproduction=data.get("require_reproduction", True),
            auto_reject_conditions=data.get("auto_reject_conditions", []),
            custom_checks=data.get("custom_checks", {}),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert the rule to a dictionary."""
        return {
            "vuln_type": self.vuln_type,
            "required_evidence": self.required_evidence,
            "forbidden_patterns": self.forbidden_patterns,
            "minimum_severity": self.minimum_severity,
            "require_reproduction": self.require_reproduction,
            "auto_reject_conditions": self.auto_reject_conditions,
            "custom_checks": self.custom_checks,
        }


class ValidationRulesEngine:
    """Engine for loading and managing validation rules for triage."""

    def __init__(self, rules_dir: Optional[Path] = None):
        """
        Initialize validation rules engine.

        Args:
            rules_dir: Directory containing YAML rule files (default: configs/triage_rules)
        """
        if rules_dir is None:
            rules_dir = Path("configs/triage_rules")

        self.rules_dir = Path(rules_dir)
        self.rules: Dict[str, ValidationRule] = {}
        self.default_rule: Optional[ValidationRule] = None

        # Load rules if directory exists
        if self.rules_dir.exists():
            self._load_rules()
        else:
            logging.warning(
                f"⚠️  Validation rules directory not found: {self.rules_dir}"
            )
            self._create_fallback_rules()

    def _load_rules(self) -> None:
        """Load all YAML rule files from the rules directory."""
        rule_files = list(self.rules_dir.glob("*.yaml"))

        if not rule_files:
            logging.warning(f"⚠️  No validation rule files found in {self.rules_dir}")
            self._create_fallback_rules()
            return

        for rule_file in rule_files:
            try:
                self._load_rule_file(rule_file)
            except Exception as e:
                logging.error(f"❌ Failed to load rule file {rule_file}: {e}")

        # Load default rule if it exists
        if "default" in self.rules:
            self.default_rule = self.rules["default"]
            logging.info("✅ Loaded default validation rule")
        else:
            logging.warning("⚠️  No default validation rule found, creating fallback")
            self._create_fallback_rules()

        logging.info(
            f"✅ Loaded {len(self.rules)} validation rules from {self.rules_dir}"
        )

    def _load_rule_file(self, rule_file: Path) -> None:
        """
        Load a single YAML rule file.

        Args:
            rule_file: Path to the YAML rule file
        """
        with open(rule_file, "r") as f:
            rule_data = yaml.safe_load(f)

        if not rule_data:
            logging.warning(f"⚠️  Empty rule file: {rule_file}")
            return

        # Extract vulnerability type from filename or rule data
        vuln_type = rule_data.get("vuln_type") or rule_file.stem

        # Create and store the rule
        rule = ValidationRule.from_dict(vuln_type, rule_data)
        self.rules[vuln_type] = rule

        logging.debug(f"📋 Loaded validation rule for: {vuln_type}")

    def _create_fallback_rules(self) -> None:
        """Create fallback default rules when no rules directory exists."""
        default_data = {
            "required_evidence": [
                "HTTP request/response showing the vulnerability",
                "Description of the security impact",
            ],
            "forbidden_patterns": [
                "unsupported claim",
                "no evidence provided",
                "theoretical vulnerability",
            ],
            "minimum_severity": "low",
            "require_reproduction": True,
            "auto_reject_conditions": [
                "No reproduction steps provided",
                "No evidence of actual vulnerability",
                "Information disclosure with no security impact",
            ],
            "custom_checks": {},
        }

        self.default_rule = ValidationRule.from_dict("default", default_data)
        self.rules["default"] = self.default_rule
        logging.info("✅ Created fallback default validation rule")

    def get_rule(self, vuln_type: str) -> ValidationRule:
        """
        Get validation rule for a specific vulnerability type.

        Args:
            vuln_type: Type of vulnerability (e.g., "sql_injection", "xss")

        Returns:
            ValidationRule for the specified type, or default rule if not found
        """
        # Normalize vulnerability type (convert to lowercase, replace spaces with underscores)
        normalized_type = vuln_type.lower().replace(" ", "_").replace("-", "_")

        # Try exact match first
        if normalized_type in self.rules:
            return self.rules[normalized_type]

        # Fall back to default rule
        if self.default_rule:
            logging.debug(
                f"Using default validation rule for unknown type: {vuln_type}"
            )
            return self.default_rule

        # If no default, create one on the fly
        logging.warning(
            f"⚠️  No validation rule found for {vuln_type}, creating minimal default"
        )
        self._create_fallback_rules()
        assert self.default_rule is not None
        return self.default_rule

    def get_all_rules(self) -> Dict[str, ValidationRule]:
        """Get all loaded validation rules."""
        return self.rules.copy()

    def reload_rules(self) -> None:
        """Reload all validation rules from disk."""
        self.rules.clear()
        self.default_rule = None
        self._load_rules()
        logging.info("🔄 Reloaded validation rules")

    def format_rule_for_prompt(self, vuln_type: str) -> str:
        """
        Format validation rule as a string for inclusion in LLM prompts.

        Args:
            vuln_type: Type of vulnerability

        Returns:
            Formatted string describing the validation requirements
        """
        rule = self.get_rule(vuln_type)

        formatted = f"## Validation Requirements for {rule.vuln_type}\n\n"

        if rule.required_evidence:
            formatted += "**Required Evidence:**\n"
            for evidence in rule.required_evidence:
                formatted += f"- {evidence}\n"
            formatted += "\n"

        if rule.forbidden_patterns:
            formatted += "**Forbidden Patterns (Auto-reject if found):**\n"
            for pattern in rule.forbidden_patterns:
                formatted += f"- {pattern}\n"
            formatted += "\n"

        formatted += f"**Minimum Severity:** {rule.minimum_severity.upper()}\n"
        formatted += f"**Reproduction Required:** {'Yes' if rule.require_reproduction else 'No'}\n\n"

        if rule.auto_reject_conditions:
            formatted += "**Auto-Reject Conditions:**\n"
            for condition in rule.auto_reject_conditions:
                formatted += f"- {condition}\n"
            formatted += "\n"

        if rule.custom_checks:
            formatted += "**Custom Validation Checks:**\n"
            for check_name, check_value in rule.custom_checks.items():
                formatted += f"- {check_name}: {check_value}\n"

        return formatted

    def save_rule(self, vuln_type: str, rule: ValidationRule) -> None:
        """
        Save a validation rule to disk.

        Args:
            vuln_type: Type of vulnerability
            rule: ValidationRule to save
        """
        # Ensure rules directory exists
        self.rules_dir.mkdir(parents=True, exist_ok=True)

        # Save to YAML file
        rule_file = self.rules_dir / f"{vuln_type}.yaml"
        with open(rule_file, "w") as f:
            yaml.safe_dump(rule.to_dict(), f, default_flow_style=False, sort_keys=False)

        # Update in-memory cache
        self.rules[vuln_type] = rule

        logging.info(f"✅ Saved validation rule for {vuln_type} to {rule_file}")

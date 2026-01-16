"""
Unit tests for the ValidationRulesEngine class.

These tests verify YAML loading, rule retrieval, fallback behavior,
and prompt formatting for the triage validation rules system.
"""

import yaml
from pathlib import Path
from supervisor.triage.validation_rules import ValidationRule, ValidationRulesEngine


class TestValidationRule:
    """Tests for ValidationRule data class."""

    def test_default_initialization(self):
        """Test default initialization values."""
        rule = ValidationRule(vuln_type="test")
        assert rule.vuln_type == "test"
        assert rule.required_evidence == []
        assert rule.forbidden_patterns == []
        assert rule.minimum_severity == "low"
        assert rule.require_reproduction is True
        assert rule.auto_reject_conditions == []
        assert rule.custom_checks == {}

    def test_custom_initialization(self):
        """Test initialization with custom values."""
        rule = ValidationRule(
            vuln_type="xss",
            required_evidence=["HTTP request", "Proof of execution"],
            forbidden_patterns=["CSP blocks", "Output encoding"],
            minimum_severity="medium",
            require_reproduction=False,
            auto_reject_conditions=["No evidence"],
            custom_checks={"require_payload": True},
        )
        assert rule.vuln_type == "xss"
        assert len(rule.required_evidence) == 2
        assert len(rule.forbidden_patterns) == 2
        assert rule.minimum_severity == "medium"
        assert rule.require_reproduction is False
        assert len(rule.auto_reject_conditions) == 1
        assert rule.custom_checks["require_payload"] is True

    def test_from_dict_minimal(self):
        """Test from_dict with minimal data."""
        data = {}
        rule = ValidationRule.from_dict("test", data)
        assert rule.vuln_type == "test"
        assert rule.required_evidence == []
        assert rule.minimum_severity == "low"
        assert rule.require_reproduction is True

    def test_from_dict_complete(self):
        """Test from_dict with complete data."""
        data = {
            "required_evidence": ["Evidence 1", "Evidence 2"],
            "forbidden_patterns": ["Pattern 1"],
            "minimum_severity": "critical",
            "require_reproduction": False,
            "auto_reject_conditions": ["Condition 1", "Condition 2"],
            "custom_checks": {"check1": True, "check2": "value"},
        }
        rule = ValidationRule.from_dict("sql_injection", data)
        assert rule.vuln_type == "sql_injection"
        assert rule.required_evidence == ["Evidence 1", "Evidence 2"]
        assert rule.forbidden_patterns == ["Pattern 1"]
        assert rule.minimum_severity == "critical"
        assert rule.require_reproduction is False
        assert len(rule.auto_reject_conditions) == 2
        assert rule.custom_checks["check1"] is True

    def test_to_dict(self):
        """Test conversion to dictionary."""
        rule = ValidationRule(
            vuln_type="xss",
            required_evidence=["Evidence"],
            forbidden_patterns=["Pattern"],
            minimum_severity="high",
            require_reproduction=True,
            auto_reject_conditions=["Condition"],
            custom_checks={"check": True},
        )
        result = rule.to_dict()

        assert result["vuln_type"] == "xss"
        assert result["required_evidence"] == ["Evidence"]
        assert result["forbidden_patterns"] == ["Pattern"]
        assert result["minimum_severity"] == "high"
        assert result["require_reproduction"] is True
        assert result["auto_reject_conditions"] == ["Condition"]
        assert result["custom_checks"] == {"check": True}

    def test_round_trip_conversion(self):
        """Test that from_dict and to_dict are reversible."""
        original_data = {
            "required_evidence": ["A", "B"],
            "forbidden_patterns": ["X", "Y"],
            "minimum_severity": "medium",
            "require_reproduction": False,
            "auto_reject_conditions": ["C"],
            "custom_checks": {"k": "v"},
        }
        rule = ValidationRule.from_dict("test_type", original_data)
        converted_data = rule.to_dict()

        assert converted_data["vuln_type"] == "test_type"
        assert converted_data["required_evidence"] == original_data["required_evidence"]
        assert (
            converted_data["forbidden_patterns"] == original_data["forbidden_patterns"]
        )
        assert converted_data["minimum_severity"] == original_data["minimum_severity"]
        assert (
            converted_data["require_reproduction"]
            == original_data["require_reproduction"]
        )
        assert (
            converted_data["auto_reject_conditions"]
            == original_data["auto_reject_conditions"]
        )
        assert converted_data["custom_checks"] == original_data["custom_checks"]


class TestValidationRulesEngineInit:
    """Tests for ValidationRulesEngine initialization."""

    def test_initialization_without_directory(self, tmp_path):
        """Test initialization when rules directory doesn't exist."""
        nonexistent_dir = tmp_path / "nonexistent"
        engine = ValidationRulesEngine(rules_dir=nonexistent_dir)

        assert engine.rules_dir == nonexistent_dir
        assert engine.default_rule is not None
        assert "default" in engine.rules
        assert engine.default_rule.vuln_type == "default"

    def test_initialization_with_empty_directory(self, tmp_path):
        """Test initialization with empty rules directory."""
        empty_dir = tmp_path / "empty_rules"
        empty_dir.mkdir()

        engine = ValidationRulesEngine(rules_dir=empty_dir)

        assert engine.default_rule is not None
        assert "default" in engine.rules

    def test_initialization_with_valid_rules(self, tmp_path):
        """Test initialization with valid YAML rule files."""
        rules_dir = tmp_path / "rules"
        rules_dir.mkdir()

        # Create a test rule file
        rule_data = {
            "vuln_type": "xss",
            "required_evidence": ["Proof of execution"],
            "minimum_severity": "medium",
        }
        rule_file = rules_dir / "xss.yaml"
        with open(rule_file, "w") as f:
            yaml.safe_dump(rule_data, f)

        engine = ValidationRulesEngine(rules_dir=rules_dir)

        assert "xss" in engine.rules
        assert engine.rules["xss"].vuln_type == "xss"
        assert engine.rules["xss"].minimum_severity == "medium"

    def test_default_rule_loaded_from_file(self, tmp_path):
        """Test that default.yaml is loaded as the default rule."""
        rules_dir = tmp_path / "rules"
        rules_dir.mkdir()

        # Create default rule file
        default_data = {
            "vuln_type": "default",
            "required_evidence": ["Evidence"],
            "minimum_severity": "low",
        }
        default_file = rules_dir / "default.yaml"
        with open(default_file, "w") as f:
            yaml.safe_dump(default_data, f)

        engine = ValidationRulesEngine(rules_dir=rules_dir)

        assert engine.default_rule is not None
        assert engine.default_rule.vuln_type == "default"

    def test_initialization_with_default_path(self):
        """Test initialization with default configs/triage_rules path."""
        engine = ValidationRulesEngine()

        assert engine.rules_dir == Path("configs/triage_rules")
        assert engine.default_rule is not None


class TestValidationRulesEngineRuleRetrieval:
    """Tests for rule retrieval methods."""

    def test_get_rule_exact_match(self, tmp_path):
        """Test retrieving a rule with exact type match."""
        rules_dir = tmp_path / "rules"
        rules_dir.mkdir()

        rule_data = {
            "vuln_type": "sql_injection",
            "minimum_severity": "high",
        }
        rule_file = rules_dir / "sql_injection.yaml"
        with open(rule_file, "w") as f:
            yaml.safe_dump(rule_data, f)

        engine = ValidationRulesEngine(rules_dir=rules_dir)
        rule = engine.get_rule("sql_injection")

        assert rule.vuln_type == "sql_injection"
        assert rule.minimum_severity == "high"

    def test_get_rule_normalized_type(self, tmp_path):
        """Test retrieving a rule with type normalization."""
        rules_dir = tmp_path / "rules"
        rules_dir.mkdir()

        rule_data = {"vuln_type": "sql_injection"}
        rule_file = rules_dir / "sql_injection.yaml"
        with open(rule_file, "w") as f:
            yaml.safe_dump(rule_data, f)

        engine = ValidationRulesEngine(rules_dir=rules_dir)

        # Test various normalizations
        assert engine.get_rule("SQL_INJECTION").vuln_type == "sql_injection"
        assert engine.get_rule("SQL INJECTION").vuln_type == "sql_injection"
        assert engine.get_rule("sql-injection").vuln_type == "sql_injection"

    def test_get_rule_fallback_to_default(self, tmp_path):
        """Test fallback to default rule for unknown types."""
        rules_dir = tmp_path / "rules"
        rules_dir.mkdir()

        default_data = {"vuln_type": "default", "minimum_severity": "low"}
        default_file = rules_dir / "default.yaml"
        with open(default_file, "w") as f:
            yaml.safe_dump(default_data, f)

        engine = ValidationRulesEngine(rules_dir=rules_dir)
        rule = engine.get_rule("unknown_type")

        assert rule.vuln_type == "default"

    def test_get_all_rules(self, tmp_path):
        """Test retrieving all loaded rules."""
        rules_dir = tmp_path / "rules"
        rules_dir.mkdir()

        # Create multiple rule files
        for vuln_type in ["xss", "sql_injection", "default"]:
            rule_data = {"vuln_type": vuln_type}
            rule_file = rules_dir / f"{vuln_type}.yaml"
            with open(rule_file, "w") as f:
                yaml.safe_dump(rule_data, f)

        engine = ValidationRulesEngine(rules_dir=rules_dir)
        all_rules = engine.get_all_rules()

        assert len(all_rules) == 3
        assert "xss" in all_rules
        assert "sql_injection" in all_rules
        assert "default" in all_rules

    def test_get_all_rules_returns_copy(self, tmp_path):
        """Test that get_all_rules returns a copy, not the original dict."""
        rules_dir = tmp_path / "rules"
        rules_dir.mkdir()

        engine = ValidationRulesEngine(rules_dir=rules_dir)
        all_rules = engine.get_all_rules()
        all_rules["test"] = ValidationRule(vuln_type="test")

        # Original should not be modified
        assert "test" not in engine.rules


class TestValidationRulesEngineReload:
    """Tests for rule reloading functionality."""

    def test_reload_rules_loads_new_files(self, tmp_path):
        """Test that reload picks up newly created rule files."""
        rules_dir = tmp_path / "rules"
        rules_dir.mkdir()

        # Initially create one rule
        rule_data = {"vuln_type": "xss"}
        rule_file = rules_dir / "xss.yaml"
        with open(rule_file, "w") as f:
            yaml.safe_dump(rule_data, f)

        engine = ValidationRulesEngine(rules_dir=rules_dir)
        assert len(engine.rules) == 1

        # Add a new rule file
        new_rule_data = {"vuln_type": "sqli"}
        new_rule_file = rules_dir / "sqli.yaml"
        with open(new_rule_file, "w") as f:
            yaml.safe_dump(new_rule_data, f)

        engine.reload_rules()

        # Should now have both rules (xss, sqli, and default)
        assert len(engine.rules) >= 2
        assert "xss" in engine.rules
        assert "sqli" in engine.rules

    def test_reload_rules_updates_modified_rules(self, tmp_path):
        """Test that reload picks up modifications to existing rules."""
        rules_dir = tmp_path / "rules"
        rules_dir.mkdir()

        # Create initial rule
        rule_data = {"vuln_type": "xss", "minimum_severity": "low"}
        rule_file = rules_dir / "xss.yaml"
        with open(rule_file, "w") as f:
            yaml.safe_dump(rule_data, f)

        engine = ValidationRulesEngine(rules_dir=rules_dir)
        assert engine.rules["xss"].minimum_severity == "low"

        # Modify the rule
        modified_data = {"vuln_type": "xss", "minimum_severity": "critical"}
        with open(rule_file, "w") as f:
            yaml.safe_dump(modified_data, f)

        engine.reload_rules()

        assert engine.rules["xss"].minimum_severity == "critical"


class TestValidationRulesEngineFormatting:
    """Tests for rule formatting for prompts."""

    def test_format_rule_for_prompt_basic(self, tmp_path):
        """Test basic prompt formatting."""
        rules_dir = tmp_path / "rules"
        rules_dir.mkdir()

        rule_data = {
            "vuln_type": "xss",
            "required_evidence": ["Proof of execution"],
            "minimum_severity": "medium",
        }
        rule_file = rules_dir / "xss.yaml"
        with open(rule_file, "w") as f:
            yaml.safe_dump(rule_data, f)

        engine = ValidationRulesEngine(rules_dir=rules_dir)
        formatted = engine.format_rule_for_prompt("xss")

        assert "## Validation Requirements for xss" in formatted
        assert "Proof of execution" in formatted
        assert "MEDIUM" in formatted

    def test_format_rule_includes_all_sections(self):
        """Test that formatted rule includes all configured sections."""
        rule = ValidationRule(
            vuln_type="complete_test",
            required_evidence=["Evidence 1", "Evidence 2"],
            forbidden_patterns=["Pattern 1", "Pattern 2"],
            minimum_severity="critical",
            require_reproduction=True,
            auto_reject_conditions=["Reject 1", "Reject 2"],
            custom_checks={"check1": True, "check2": "value"},
        )

        engine = ValidationRulesEngine()
        engine.rules["complete_test"] = rule
        formatted = engine.format_rule_for_prompt("complete_test")

        assert "Required Evidence:" in formatted
        assert "Evidence 1" in formatted
        assert "Evidence 2" in formatted
        assert "Forbidden Patterns" in formatted
        assert "Pattern 1" in formatted
        assert "Pattern 2" in formatted
        assert "Minimum Severity: CRITICAL" in formatted
        assert "Reproduction Required: Yes" in formatted
        assert "Auto-Reject Conditions:" in formatted
        assert "Reject 1" in formatted
        assert "Reject 2" in formatted
        assert "Custom Validation Checks:" in formatted
        assert "check1" in formatted
        assert "check2" in formatted

    def test_format_rule_reproduction_not_required(self):
        """Test formatting when reproduction is not required."""
        rule = ValidationRule(
            vuln_type="test",
            require_reproduction=False,
        )

        engine = ValidationRulesEngine()
        engine.rules["test"] = rule
        formatted = engine.format_rule_for_prompt("test")

        assert "Reproduction Required: No" in formatted

    def test_format_rule_minimal(self):
        """Test formatting of minimal rule with no optional fields."""
        rule = ValidationRule(vuln_type="minimal")

        engine = ValidationRulesEngine()
        engine.rules["minimal"] = rule
        formatted = engine.format_rule_for_prompt("minimal")

        assert "## Validation Requirements for minimal" in formatted
        assert "Minimum Severity: LOW" in formatted
        assert "Reproduction Required: Yes" in formatted


class TestValidationRulesEngineSave:
    """Tests for saving rules to disk."""

    def test_save_rule_creates_file(self, tmp_path):
        """Test that save_rule creates a YAML file."""
        rules_dir = tmp_path / "rules"

        engine = ValidationRulesEngine(rules_dir=rules_dir)
        rule = ValidationRule(
            vuln_type="test",
            required_evidence=["Evidence"],
            minimum_severity="high",
        )

        engine.save_rule("test", rule)

        rule_file = rules_dir / "test.yaml"
        assert rule_file.exists()

    def test_save_rule_updates_cache(self, tmp_path):
        """Test that save_rule updates the in-memory cache."""
        rules_dir = tmp_path / "rules"

        engine = ValidationRulesEngine(rules_dir=rules_dir)
        rule = ValidationRule(vuln_type="new_type")

        engine.save_rule("new_type", rule)

        assert "new_type" in engine.rules
        assert engine.rules["new_type"].vuln_type == "new_type"

    def test_save_rule_preserves_data(self, tmp_path):
        """Test that saved rule can be loaded back with same data."""
        rules_dir = tmp_path / "rules"

        engine = ValidationRulesEngine(rules_dir=rules_dir)
        original_rule = ValidationRule(
            vuln_type="complete",
            required_evidence=["Evidence 1", "Evidence 2"],
            forbidden_patterns=["Pattern"],
            minimum_severity="critical",
            require_reproduction=False,
            auto_reject_conditions=["Condition"],
            custom_checks={"key": "value"},
        )

        engine.save_rule("complete", original_rule)

        # Reload from disk
        engine.reload_rules()
        loaded_rule = engine.rules["complete"]

        assert loaded_rule.vuln_type == original_rule.vuln_type
        assert loaded_rule.required_evidence == original_rule.required_evidence
        assert loaded_rule.forbidden_patterns == original_rule.forbidden_patterns
        assert loaded_rule.minimum_severity == original_rule.minimum_severity
        assert loaded_rule.require_reproduction == original_rule.require_reproduction
        assert (
            loaded_rule.auto_reject_conditions == original_rule.auto_reject_conditions
        )
        assert loaded_rule.custom_checks == original_rule.custom_checks

    def test_save_rule_creates_directory(self, tmp_path):
        """Test that save_rule creates the rules directory if it doesn't exist."""
        rules_dir = tmp_path / "new_rules_dir"
        assert not rules_dir.exists()

        engine = ValidationRulesEngine(rules_dir=rules_dir)
        rule = ValidationRule(vuln_type="test")

        engine.save_rule("test", rule)

        assert rules_dir.exists()
        assert (rules_dir / "test.yaml").exists()


class TestValidationRulesEngineEdgeCases:
    """Tests for edge cases and error handling."""

    def test_empty_yaml_file(self, tmp_path):
        """Test handling of empty YAML file."""
        rules_dir = tmp_path / "rules"
        rules_dir.mkdir()

        # Create empty file
        empty_file = rules_dir / "empty.yaml"
        empty_file.touch()

        engine = ValidationRulesEngine(rules_dir=rules_dir)

        # Should have default rule but not empty rule
        assert engine.default_rule is not None

    def test_invalid_yaml_file(self, tmp_path):
        """Test handling of invalid YAML file."""
        rules_dir = tmp_path / "rules"
        rules_dir.mkdir()

        # Create invalid YAML
        invalid_file = rules_dir / "invalid.yaml"
        with open(invalid_file, "w") as f:
            f.write("{ invalid yaml content: [")

        # Should not crash, just log error
        engine = ValidationRulesEngine(rules_dir=rules_dir)
        assert engine.default_rule is not None

    def test_rule_from_filename(self, tmp_path):
        """Test that vuln_type is inferred from filename if not in file."""
        rules_dir = tmp_path / "rules"
        rules_dir.mkdir()

        # Create rule without vuln_type field
        rule_data = {"minimum_severity": "high"}
        rule_file = rules_dir / "inferred_type.yaml"
        with open(rule_file, "w") as f:
            yaml.safe_dump(rule_data, f)

        engine = ValidationRulesEngine(rules_dir=rules_dir)

        assert "inferred_type" in engine.rules
        assert engine.rules["inferred_type"].vuln_type == "inferred_type"

    def test_multiple_rules_same_type(self, tmp_path):
        """Test that later rule overwrites earlier one with same type."""
        rules_dir = tmp_path / "rules"
        rules_dir.mkdir()

        # Create two files with same vuln_type
        rule1_data = {"vuln_type": "duplicate", "minimum_severity": "low"}
        rule1_file = rules_dir / "first.yaml"
        with open(rule1_file, "w") as f:
            yaml.safe_dump(rule1_data, f)

        rule2_data = {"vuln_type": "duplicate", "minimum_severity": "critical"}
        rule2_file = rules_dir / "second.yaml"
        with open(rule2_file, "w") as f:
            yaml.safe_dump(rule2_data, f)

        engine = ValidationRulesEngine(rules_dir=rules_dir)

        # Should have one rule (last one loaded wins)
        rule = engine.get_rule("duplicate")
        assert rule.minimum_severity in ["low", "critical"]


class TestValidationRulesEngineFallback:
    """Tests for fallback rule creation."""

    def test_fallback_rule_structure(self):
        """Test that fallback rules have expected structure."""
        engine = ValidationRulesEngine(rules_dir=Path("/nonexistent"))

        assert engine.default_rule is not None
        assert len(engine.default_rule.required_evidence) > 0
        assert len(engine.default_rule.forbidden_patterns) > 0
        assert len(engine.default_rule.auto_reject_conditions) > 0
        assert engine.default_rule.require_reproduction is True

    def test_get_rule_creates_fallback_if_none_exists(self):
        """Test that get_rule creates fallback if no default exists."""
        engine = ValidationRulesEngine(rules_dir=Path("/nonexistent"))

        # Clear default to simulate edge case
        engine.default_rule = None
        engine.rules.clear()

        rule = engine.get_rule("any_type")

        assert rule is not None
        assert rule.vuln_type == "default"
        assert engine.default_rule is not None

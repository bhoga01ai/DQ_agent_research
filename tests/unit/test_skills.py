"""Unit tests for skill framework."""

import pytest
from dq_agent.results.models import TableRef, Severity, FindingStatus
from dq_agent.skills.base import SkillContext
from dq_agent.skills.completeness_check import CompletenessCheckSkill
from dq_agent.skills.schema_validation import SchemaValidationSkill
from dq_agent.skills.uniqueness_duplicate import UniquenessCheckSkill
from dq_agent.skills.registry import get_registry, register_skill


def test_skill_registration():
    """Test that skills can be registered."""
    registry = get_registry()
    skill = CompletenessCheckSkill()
    register_skill(skill)

    assert registry.get("completeness_check") is not None
    assert "completeness_check" in registry.list_skills()


def test_completeness_check_config_validation():
    """Test completeness check config validation."""
    skill = CompletenessCheckSkill()

    # Valid config
    valid_config = {
        "columns": ["col1", "col2"],
        "null_threshold_pct": 5.0,
    }
    is_valid, err = skill.validate_config(valid_config)
    assert is_valid
    assert err is None

    # Missing columns
    invalid_config = {"null_threshold_pct": 5.0}
    is_valid, err = skill.validate_config(invalid_config)
    assert not is_valid
    assert "columns list is required" in err

    # Invalid threshold
    invalid_config = {
        "columns": ["col1"],
        "null_threshold_pct": 150,
    }
    is_valid, err = skill.validate_config(invalid_config)
    assert not is_valid
    assert "between 0 and 100" in err


def test_skill_execution():
    """Test running a skill."""
    skill = CompletenessCheckSkill()
    table_ref = TableRef(project="test-proj", dataset="test_ds", table="test_tbl", layer="silver")

    context = SkillContext(
        run_id="run-123",
        table_ref=table_ref,
        check_config={
            "columns": ["col1", "col2"],
            "null_threshold_pct": 5.0,
        },
    )

    findings = skill.run(context)
    assert len(findings) > 0
    assert findings[0].run_id == "run-123"
    assert findings[0].check_type == "completeness_check"
    assert findings[0].table_ref.full_path == "test-proj.test_ds.test_tbl"


def test_uniqueness_check_config_validation():
    """Test uniqueness check config validation."""
    skill = UniquenessCheckSkill()

    valid_config = {
        "key_columns": ["id"],
        "max_duplicate_rate_pct": 0.0,
    }
    is_valid, err = skill.validate_config(valid_config)
    assert is_valid

    # Missing key_columns
    invalid_config = {"max_duplicate_rate_pct": 0.0}
    is_valid, err = skill.validate_config(invalid_config)
    assert not is_valid
    assert "key_columns" in err


def test_schema_validation_config_validation():
    """Test schema validation config validation."""
    skill = SchemaValidationSkill()

    valid_config = {
        "expected_schema_ref": "schemas/bronze/orders.json",
    }
    is_valid, err = skill.validate_config(valid_config)
    assert is_valid

    # Missing expected_schema_ref
    invalid_config = {}
    is_valid, err = skill.validate_config(invalid_config)
    assert not is_valid
    assert "expected_schema_ref" in err


def test_severity_comparison():
    """Test Severity enum comparison."""
    assert Severity.CRITICAL > Severity.HIGH
    assert Severity.CRITICAL >= Severity.CRITICAL
    assert Severity.LOW < Severity.HIGH
    assert Severity.INFO <= Severity.INFO

"""Unit tests for configuration loading and resolution."""

import pytest
from pathlib import Path
from dq_agent.config.loader import ConfigLoader
from dq_agent.results.models import TableRef


def test_config_loader_load_defaults():
    """Test loading layer defaults."""
    config_dir = Path("configs")
    loader = ConfigLoader(config_dir)

    # Load bronze defaults
    defaults = loader.load_defaults("bronze")
    assert defaults.completeness_check is not None
    assert defaults.completeness_check.enabled is True
    assert defaults.schema_validation is not None


def test_config_loader_load_table():
    """Test loading table-specific config."""
    config_dir = Path("configs")
    loader = ConfigLoader(config_dir)

    table_ref = TableRef(project="my-project", dataset="bronze", table="orders_raw", layer="bronze")
    config = loader.load_table_config(table_ref)

    assert config.table.table == "orders_raw"
    assert config.layer == "bronze"
    assert config.completeness_check is not None
    # CheckConfig stores extra fields as attributes, not in .extra dict
    assert hasattr(config.completeness_check, "columns")
    assert "order_id" in config.completeness_check.columns


def test_config_loader_resolve_skills():
    """Test deterministic skill resolution."""
    config_dir = Path("configs")
    loader = ConfigLoader(config_dir)

    table_ref = TableRef(project="my-project", dataset="silver", table="orders_enriched", layer="silver")
    skills = loader.resolve_skills(table_ref)

    # Should have enabled skills from the config
    skill_names = [s["skill_name"] for s in skills]
    assert "completeness_check" in skill_names
    assert "uniqueness_duplicate" in skill_names
    assert "schema_validation" in skill_names

    # Verify each skill has config and severity
    for skill in skills:
        assert "skill_name" in skill
        assert "check_config" in skill
        assert "severity" in skill
        assert skill["severity"] in ["info", "low", "medium", "high", "critical"]


def test_config_not_found():
    """Test that missing config raises error."""
    config_dir = Path("configs")
    loader = ConfigLoader(config_dir)

    table_ref = TableRef(
        project="my-project", dataset="nonexistent", table="nonexistent", layer="bronze"
    )
    with pytest.raises(FileNotFoundError):
        loader.load_table_config(table_ref)

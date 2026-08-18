"""Unit tests for markdown skill parsing and Vertex AI integration."""

import pytest
from pathlib import Path
from dq_agent.skills.markdown_loader import SkillMarkdownParser, SkillMarkdownLoader
from dq_agent.gcp.tool_builder import VertexAIToolBuilder


def test_markdown_parser_valid_frontmatter():
    """Test parsing markdown with valid YAML front matter."""
    markdown = """---
name: test_skill
description: "Test description"
applicable_layers:
  - bronze
  - silver
---

# Test Skill

This is a test skill markdown.

```sql
SELECT * FROM table
```
"""
    parsed = SkillMarkdownParser.parse(markdown)

    assert parsed["metadata"]["name"] == "test_skill"
    assert parsed["metadata"]["description"] == "Test description"
    assert "bronze" in parsed["metadata"]["applicable_layers"]
    assert "This is a test skill" in parsed["content"]
    assert "SELECT * FROM table" in parsed["sql_template"]


def test_markdown_parser_missing_frontmatter():
    """Test that parser fails without front matter."""
    markdown = "# No Front Matter\nContent here"

    with pytest.raises(ValueError, match="YAML front matter"):
        SkillMarkdownParser.parse(markdown)


def test_markdown_loader_load_skill():
    """Test loading a single markdown skill."""
    loader = SkillMarkdownLoader(Path("src/dq_agent/skills"))

    # Should be able to load completeness_check
    skill = loader.load_skill("completeness_check")
    assert skill["metadata"]["name"] == "completeness_check"
    assert "bronze" in skill["metadata"]["applicable_layers"]
    assert skill["sql_template"] is not None


def test_markdown_loader_list_skills():
    """Test listing available skills."""
    loader = SkillMarkdownLoader(Path("src/dq_agent/skills"))
    skills = loader.list_skills()

    assert "completeness_check" in skills
    assert "schema_validation" in skills
    assert "uniqueness_duplicate" in skills


def test_markdown_loader_list_by_layer():
    """Test filtering skills by layer."""
    loader = SkillMarkdownLoader(Path("src/dq_agent/skills"))

    silver_skills = loader.list_skills_for_layer("silver")
    assert "completeness_check" in silver_skills
    assert "uniqueness_duplicate" in silver_skills

    gold_skills = loader.list_skills_for_layer("gold")
    assert "schema_validation" in gold_skills


def test_vertexai_tool_builder():
    """Test building Vertex AI tool definitions from skill metadata."""
    metadata = {
        "name": "completeness_check",
        "description": "Detects null values",
        "required_config_keys": ["columns", "null_threshold_pct"],
    }

    tool_def = VertexAIToolBuilder.build_tool_definition(metadata)

    assert tool_def["info"]["title"] == "completeness_check"
    assert tool_def["info"]["description"] == "Detects null values"
    assert "columns" in tool_def["paths"]["/execute"]["post"]["requestBody"]["content"][
        "application/json"
    ]["schema"]["properties"]
    assert "null_threshold_pct" in tool_def["paths"]["/execute"]["post"]["requestBody"]["content"][
        "application/json"
    ]["schema"]["properties"]


def test_vertexai_tool_dict():
    """Test building simplified tool dict for agent."""
    metadata = {
        "name": "schema_validation",
        "description": "Validates schema",
    }

    tool = VertexAIToolBuilder.build_tool_dict("schema_validation", metadata)

    assert tool["name"] == "schema_validation"
    assert tool["description"] == "Validates schema"
    assert "project" in tool["parameters"]["properties"]
    assert "layer" in tool["parameters"]["properties"]

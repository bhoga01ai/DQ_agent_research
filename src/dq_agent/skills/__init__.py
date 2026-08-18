"""DQ skills framework — supports Python-based and Markdown-based skills."""

from dq_agent.skills.base import Skill, SkillContext
from dq_agent.skills.registry import (
    get_registry,
    register_skill,
    register_markdown_skill,
    load_markdown_skills,
    SkillRegistry,
)
from dq_agent.skills.markdown_loader import SkillMarkdownLoader, SkillMarkdownParser

__all__ = [
    "Skill",
    "SkillContext",
    "get_registry",
    "register_skill",
    "register_markdown_skill",
    "load_markdown_skills",
    "SkillRegistry",
    "SkillMarkdownLoader",
    "SkillMarkdownParser",
]

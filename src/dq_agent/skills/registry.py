"""Skill registry: supports both Python-based and Markdown-based skills."""

from typing import Optional, Dict, Any
from pathlib import Path
from dq_agent.skills.base import Skill


class SkillRegistry:
    """Global registry for all available skills (Python-based and markdown-based)."""

    def __init__(self):
        self._python_skills: Dict[str, Skill] = {}  # Legacy Python class skills
        self._markdown_skills: Dict[str, Dict[str, Any]] = {}  # New markdown-based skills

    def register(self, skill: Skill) -> None:
        """Register a Python-based skill."""
        if skill.name in self._python_skills:
            raise ValueError(f"Skill '{skill.name}' already registered")
        self._python_skills[skill.name] = skill

    def register_markdown_skill(self, skill_name: str, skill_data: Dict[str, Any]) -> None:
        """Register a markdown-based skill."""
        if skill_name in self._markdown_skills:
            raise ValueError(f"Markdown skill '{skill_name}' already registered")
        self._markdown_skills[skill_name] = skill_data

    def load_markdown_skills(self, skills_dir: Path) -> None:
        """Load all markdown skills from a directory."""
        from dq_agent.skills.markdown_loader import SkillMarkdownLoader

        loader = SkillMarkdownLoader(skills_dir)
        for skill_name in loader.list_skills():
            try:
                skill_data = loader.load_skill(skill_name)
                self.register_markdown_skill(skill_name, skill_data)
            except Exception as e:
                print(f"Warning: Failed to load markdown skill '{skill_name}': {e}")

    def get(self, name: str) -> Optional[Any]:
        """Retrieve a skill by name (Python or markdown)."""
        if name in self._python_skills:
            return self._python_skills[name]
        if name in self._markdown_skills:
            return self._markdown_skills[name]
        return None

    def get_metadata(self, name: str) -> Optional[Dict[str, Any]]:
        """Get skill metadata."""
        skill = self.get(name)
        if skill is None:
            return None

        # Python skill
        if isinstance(skill, Skill):
            return skill.manifest()
        # Markdown skill
        if isinstance(skill, dict) and "metadata" in skill:
            return skill["metadata"]
        return None

    def list_skills(self) -> list[str]:
        """List all registered skill names."""
        return sorted(list(self._python_skills.keys()) + list(self._markdown_skills.keys()))

    def list_for_layer(self, layer: str) -> list[str]:
        """List skill names applicable to a layer."""
        applicable = []

        # Python skills
        for skill in self._python_skills.values():
            if layer in skill.applicable_layers:
                applicable.append(skill.name)

        # Markdown skills
        for name, skill_data in self._markdown_skills.items():
            if layer in skill_data.get("metadata", {}).get("applicable_layers", []):
                applicable.append(name)

        return sorted(applicable)

    def manifest(self) -> Dict[str, Dict[str, Any]]:
        """Return manifests for all registered skills."""
        manifests = {}

        # Python skills
        for name, skill in self._python_skills.items():
            manifests[name] = skill.manifest()

        # Markdown skills
        for name, skill_data in self._markdown_skills.items():
            manifests[name] = skill_data.get("metadata", {})

        return manifests


# Global singleton
_global_registry = SkillRegistry()


def get_registry() -> SkillRegistry:
    """Get the global skill registry."""
    return _global_registry


def register_skill(skill: Skill) -> None:
    """Register a Python-based skill globally."""
    _global_registry.register(skill)


def register_markdown_skill(skill_name: str, skill_data: Dict[str, Any]) -> None:
    """Register a markdown-based skill globally."""
    _global_registry.register_markdown_skill(skill_name, skill_data)


def load_markdown_skills(skills_dir: Path) -> None:
    """Load all markdown skills from directory."""
    _global_registry.load_markdown_skills(skills_dir)

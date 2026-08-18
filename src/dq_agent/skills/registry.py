"""Skill registry: global registry of available skills."""

from typing import Optional, Dict
from dq_agent.skills.base import Skill


class SkillRegistry:
    """Global registry for all available skills."""

    def __init__(self):
        self._skills: Dict[str, Skill] = {}

    def register(self, skill: Skill) -> None:
        """Register a skill."""
        if skill.name in self._skills:
            raise ValueError(f"Skill '{skill.name}' already registered")
        self._skills[skill.name] = skill

    def get(self, name: str) -> Optional[Skill]:
        """Retrieve a skill by name."""
        return self._skills.get(name)

    def list_skills(self) -> list[str]:
        """List all registered skill names."""
        return list(self._skills.keys())

    def list_for_layer(self, layer: str) -> list[Skill]:
        """List all skills applicable to a layer."""
        return [s for s in self._skills.values() if layer in s.applicable_layers]

    def manifest(self) -> dict:
        """Return manifests for all registered skills."""
        return {name: skill.manifest() for name, skill in self._skills.items()}


# Global singleton
_global_registry = SkillRegistry()


def get_registry() -> SkillRegistry:
    """Get the global skill registry."""
    return _global_registry


def register_skill(skill: Skill) -> None:
    """Register a skill globally."""
    _global_registry.register(skill)

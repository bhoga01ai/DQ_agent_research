"""Deterministic skill resolution and dispatch logic."""

from typing import Optional
from uuid import uuid4

from dq_agent.config.loader import ConfigLoader
from dq_agent.results.models import TableRef
from dq_agent.skills.base import SkillContext
from dq_agent.skills.registry import get_registry


class SkillResolver:
    """Resolves which skills to run for a given table, deterministically."""

    def __init__(self, config_loader: ConfigLoader):
        self.config_loader = config_loader
        self.registry = get_registry()

    def resolve_skills_for_table(
        self, table_ref: TableRef, event_type: str = "data_landed"
    ) -> list[dict]:
        """
        Resolve the list of skills to run for a table.
        Returns list of {skill_name, severity, context}.
        """
        skills_to_run = self.config_loader.resolve_skills(table_ref, event_type)

        # Validate that all resolved skills are registered
        for skill_info in skills_to_run:
            skill_name = skill_info["skill_name"]
            if not self.registry.get(skill_name):
                raise ValueError(f"Skill '{skill_name}' not registered in registry")

        return skills_to_run

    def build_skill_context(
        self, table_ref: TableRef, skill_name: str, check_config: dict, run_id: Optional[str] = None
    ) -> SkillContext:
        """Build a SkillContext for a skill invocation."""
        if not run_id:
            run_id = str(uuid4())

        # Load full table config for layer_context (upstream refs, etc.)
        full_config = self.config_loader.load_with_defaults(table_ref)

        return SkillContext(
            run_id=run_id,
            table_ref=table_ref,
            layer_context={"upstream": full_config.get("upstream", {})},
            check_config=check_config,
            trigger={"event_type": "data_landed"},
        )

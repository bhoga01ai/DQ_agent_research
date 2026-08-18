"""Base class and interfaces for DQ skills."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional
from datetime import datetime

from dq_agent.results.models import Finding, TableRef


@dataclass
class SkillContext:
    """Context passed to each skill execution."""
    run_id: str
    table_ref: TableRef
    layer_context: dict[str, Any] = field(default_factory=dict)  # e.g. upstream bronze/silver refs
    check_config: dict[str, Any] = field(default_factory=dict)  # skill-specific config from rules YAML
    trigger: dict[str, Any] = field(default_factory=dict)  # {event_type, event_ts, ...}


class Skill(ABC):
    """Abstract base for all DQ check skills."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique skill identifier, e.g. 'schema_validation'."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Human-readable description."""
        pass

    @property
    def version(self) -> str:
        """Skill version (semver), default 0.1.0."""
        return "0.1.0"

    @property
    @abstractmethod
    def applicable_layers(self) -> list[str]:
        """Layers this skill applies to: ['bronze'], ['silver', 'gold'], etc."""
        pass

    @property
    @abstractmethod
    def required_config_keys(self) -> list[str]:
        """Config keys this skill requires/expects from check_config."""
        pass

    @abstractmethod
    def validate_config(self, config: dict[str, Any]) -> tuple[bool, Optional[str]]:
        """Validate check_config. Return (is_valid, error_msg)."""
        pass

    @abstractmethod
    def run(self, context: SkillContext) -> list[Finding]:
        """Execute the skill, return list of Findings."""
        pass

    def manifest(self) -> dict[str, Any]:
        """Return skill manifest (metadata)."""
        return {
            "name": self.name,
            "description": self.description,
            "version": self.version,
            "applicable_layers": self.applicable_layers,
            "required_config_keys": self.required_config_keys,
        }

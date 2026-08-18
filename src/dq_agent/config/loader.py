"""Load and merge DQ rule configurations from YAML files."""

from pathlib import Path
from typing import Optional, Dict
import yaml
from pydantic import ValidationError

from dq_agent.config.models import DQRuleConfig, DefaultsConfig
from dq_agent.results.models import TableRef


class ConfigLoader:
    """Load DQ rules from YAML files."""

    def __init__(self, config_dir: Path):
        """Initialize loader with path to configs/ directory."""
        self.config_dir = Path(config_dir)
        self._cache: Dict[str, DQRuleConfig] = {}
        self._defaults: Dict[str, DefaultsConfig] = {}

    def load_defaults(self, layer: str) -> DefaultsConfig:
        """Load layer-level defaults (e.g., configs/_defaults/bronze.yaml)."""
        if layer in self._defaults:
            return self._defaults[layer]

        defaults_path = self.config_dir / "_defaults" / f"{layer}.yaml"
        if not defaults_path.exists():
            # No defaults file, return empty defaults
            self._defaults[layer] = DefaultsConfig()
            return self._defaults[layer]

        with open(defaults_path) as f:
            data = yaml.safe_load(f) or {}
        try:
            defaults = DefaultsConfig(**data)
            self._defaults[layer] = defaults
            return defaults
        except ValidationError as e:
            raise ValueError(f"Invalid defaults config for layer {layer}: {e}")

    def load_table_config(self, table_ref: TableRef) -> DQRuleConfig:
        """Load DQ rules for a specific table."""
        cache_key = table_ref.full_path
        if cache_key in self._cache:
            return self._cache[cache_key]

        # Construct path: configs/{layer}/{table}.yaml
        config_path = self.config_dir / table_ref.layer / f"{table_ref.table}.yaml"
        if not config_path.exists():
            raise FileNotFoundError(f"DQ config not found: {config_path}")

        with open(config_path) as f:
            data = yaml.safe_load(f) or {}

        try:
            config = DQRuleConfig(**data)
            self._cache[cache_key] = config
            return config
        except ValidationError as e:
            raise ValueError(f"Invalid DQ config for {table_ref.full_path}: {e}")

    def load_with_defaults(self, table_ref: TableRef) -> Dict[str, any]:
        """Load table config merged with layer defaults."""
        table_config = self.load_table_config(table_ref)
        defaults = self.load_defaults(table_ref.layer)

        # Merge: table config takes precedence
        merged = {}
        for check_type in [
            "schema_validation",
            "completeness_check",
            "freshness_sla",
            "uniqueness_duplicate",
            "referential_integrity",
            "statistical_anomaly",
            "reconciliation",
        ]:
            default_check = getattr(defaults, check_type)
            table_check = getattr(table_config, check_type)
            if table_check is not None:
                merged[check_type] = table_check.model_dump(exclude_unset=True)
            elif default_check is not None:
                merged[check_type] = default_check.model_dump(exclude_unset=True)

        # Alerting: merge channels and take max severity
        alerting = {
            "min_severity": table_config.alerting.min_severity,
            "channels": table_config.alerting.channels or defaults.alerting.channels,
        }
        merged["alerting"] = alerting

        return merged

    def resolve_skills(
        self, table_ref: TableRef, event_type: str = "data_landed"
    ) -> list[dict]:
        """
        Resolve which skills should run for a table.
        Returns list of {skill_name, check_config, severity}.
        """
        config = self.load_with_defaults(table_ref)
        skills_to_run = []

        for skill_name, check_config in config.items():
            if skill_name == "alerting":
                continue
            if isinstance(check_config, dict) and check_config.get("enabled", True):
                severity = check_config.get("severity", "medium")
                # Extract skill-specific config (all except 'enabled' and 'severity')
                skill_config = {k: v for k, v in check_config.items() if k not in ["enabled", "severity"]}
                skills_to_run.append(
                    {
                        "skill_name": skill_name,
                        "check_config": skill_config,
                        "severity": severity,
                    }
                )

        return skills_to_run

    def clear_cache(self) -> None:
        """Clear in-memory config cache."""
        self._cache.clear()
        self._defaults.clear()

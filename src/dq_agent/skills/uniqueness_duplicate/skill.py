"""Uniqueness/duplicate detection skill."""

from typing import Any, Optional

from dq_agent.skills.base import Skill, SkillContext
from dq_agent.results.models import Finding, Severity, FindingStatus


class UniquenessCheckSkill(Skill):
    """Detects duplicate rows based on key column(s)."""

    @property
    def name(self) -> str:
        return "uniqueness_duplicate"

    @property
    def description(self) -> str:
        return "Detects duplicate rows based on key columns, reports duplicate count and sample offending keys"

    @property
    def applicable_layers(self) -> list[str]:
        return ["bronze", "silver", "gold"]

    @property
    def required_config_keys(self) -> list[str]:
        return ["key_columns", "max_duplicate_rate_pct"]

    def validate_config(self, config: dict[str, Any]) -> tuple[bool, Optional[str]]:
        """Validate required config keys."""
        if "key_columns" not in config:
            return False, "key_columns list is required"
        if not isinstance(config["key_columns"], list) or len(config["key_columns"]) == 0:
            return False, "key_columns must be a non-empty list"
        if "max_duplicate_rate_pct" not in config:
            return False, "max_duplicate_rate_pct is required"
        try:
            threshold = float(config["max_duplicate_rate_pct"])
            if not 0 <= threshold <= 100:
                return False, "max_duplicate_rate_pct must be between 0 and 100"
        except (TypeError, ValueError):
            return False, "max_duplicate_rate_pct must be a number"
        return True, None

    def run(self, context: SkillContext) -> list[Finding]:
        """
        Execute uniqueness check.
        TODO: Phase 1 implementation
        1. Build parameterized SQL to detect duplicates:
           SELECT key, COUNT(*) as cnt FROM table GROUP BY key HAVING COUNT(*) > 1
        2. Count total duplicates
        3. Calculate duplicate rate
        4. Sample offending keys (capped at 10 or configurable limit)
        5. Build findings based on duplicate_rate vs. max_duplicate_rate_pct
        """
        findings = []
        key_columns = context.check_config.get("key_columns", [])
        threshold = float(context.check_config.get("max_duplicate_rate_pct", 0))

        # Placeholder: simulate passing check
        finding = Finding.create(
            run_id=context.run_id,
            check_type=self.name,
            table_ref=context.table_ref,
            severity=Severity.HIGH,
            status=FindingStatus.PASS,
            message="Uniqueness check not yet implemented",
            extra_metadata={"key_columns": key_columns, "threshold_pct": threshold},
        )
        findings.append(finding)
        return findings

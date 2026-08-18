"""Completeness check skill: detect null/missing values in critical columns."""

from typing import Any, Optional

from dq_agent.skills.base import Skill, SkillContext
from dq_agent.results.models import Finding, Severity, FindingStatus


class CompletenessCheckSkill(Skill):
    """Checks for null/missing values in configured columns."""

    @property
    def name(self) -> str:
        return "completeness_check"

    @property
    def description(self) -> str:
        return "Detects null/missing values in critical columns, reports null rate per column"

    @property
    def applicable_layers(self) -> list[str]:
        return ["bronze", "silver", "gold"]

    @property
    def required_config_keys(self) -> list[str]:
        return ["columns", "null_threshold_pct"]

    def validate_config(self, config: dict[str, Any]) -> tuple[bool, Optional[str]]:
        """Validate required config keys."""
        if "columns" not in config:
            return False, "columns list is required"
        if not isinstance(config["columns"], list) or len(config["columns"]) == 0:
            return False, "columns must be a non-empty list"
        if "null_threshold_pct" not in config:
            return False, "null_threshold_pct is required"
        try:
            threshold = float(config["null_threshold_pct"])
            if not 0 <= threshold <= 100:
                return False, "null_threshold_pct must be between 0 and 100"
        except (TypeError, ValueError):
            return False, "null_threshold_pct must be a number"
        return True, None

    def run(self, context: SkillContext) -> list[Finding]:
        """
        Execute completeness check.
        TODO: Phase 1 implementation
        1. Build parameterized SQL: SELECT col, COUNTIF(col IS NULL)/COUNT(*) as null_rate FROM table GROUP BY col
        2. Execute against BigQuery
        3. Compare each column's null_rate against threshold
        4. Build findings for columns exceeding threshold
        """
        findings = []
        columns = context.check_config.get("columns", [])
        threshold = float(context.check_config.get("null_threshold_pct", 0))

        # Placeholder: simulate passing check
        finding = Finding.create(
            run_id=context.run_id,
            check_type=self.name,
            table_ref=context.table_ref,
            severity=Severity.MEDIUM,
            status=FindingStatus.PASS,
            message="Completeness check not yet implemented",
            extra_metadata={"columns": columns, "threshold_pct": threshold},
        )
        findings.append(finding)
        return findings

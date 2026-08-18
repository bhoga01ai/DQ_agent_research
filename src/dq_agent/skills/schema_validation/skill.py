"""Schema validation skill: compare actual table schema against expected schema."""

from typing import Any, Optional
from pathlib import Path
import json

from dq_agent.skills.base import Skill, SkillContext
from dq_agent.results.models import Finding, Severity, FindingStatus


class SchemaValidationSkill(Skill):
    """Validates table schema against an expected schema definition."""

    @property
    def name(self) -> str:
        return "schema_validation"

    @property
    def description(self) -> str:
        return "Compares actual table schema against expected schema, flags missing/extra/type-mismatched columns"

    @property
    def applicable_layers(self) -> list[str]:
        return ["bronze", "silver", "gold"]

    @property
    def required_config_keys(self) -> list[str]:
        return ["expected_schema_ref"]

    def validate_config(self, config: dict[str, Any]) -> tuple[bool, Optional[str]]:
        """Validate that expected_schema_ref is provided."""
        if "expected_schema_ref" not in config:
            return False, "expected_schema_ref is required"
        return True, None

    def run(self, context: SkillContext) -> list[Finding]:
        """
        Execute schema validation.
        For now, returns a placeholder finding.
        In Phase 1, this will query BigQuery INFORMATION_SCHEMA.COLUMNS
        and compare against the expected schema ref.
        """
        findings = []
        expected_schema_ref = context.check_config.get("expected_schema_ref")

        # TODO: Phase 1 implementation
        # 1. Load expected schema from schemas/<expected_schema_ref>
        # 2. Query INFORMATION_SCHEMA.COLUMNS from BigQuery for table_ref
        # 3. Compare schemas
        # 4. Build findings for each diff

        finding = Finding.create(
            run_id=context.run_id,
            check_type=self.name,
            table_ref=context.table_ref,
            severity=Severity.INFO,
            status=FindingStatus.PASS,
            message="Schema validation not yet implemented",
            extra_metadata={"expected_schema_ref": expected_schema_ref},
        )
        findings.append(finding)
        return findings

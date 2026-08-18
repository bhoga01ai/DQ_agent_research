"""CLI for DQ agent operations."""

import argparse
import sys
import json
from pathlib import Path
from datetime import datetime

from dq_agent.results.models import TableRef
from dq_agent.config.loader import ConfigLoader
from dq_agent.dispatch.resolver import SkillResolver
from dq_agent.skills.base import Skill
from dq_agent.skills.registry import get_registry
from dq_agent.skills.schema_validation import SchemaValidationSkill
from dq_agent.skills.completeness_check import CompletenessCheckSkill
from dq_agent.skills.uniqueness_duplicate import UniquenessCheckSkill


def register_builtin_skills():
    """Register all built-in skills (Python-based and Markdown-based)."""
    registry = get_registry()

    # Python-based skills (legacy)
    registry.register(SchemaValidationSkill())
    registry.register(CompletenessCheckSkill())
    registry.register(UniquenessCheckSkill())

    # Load markdown-based skills from src/dq_agent/skills/
    from dq_agent.skills import load_markdown_skills

    skills_dir = Path(__file__).parent / "skills"
    try:
        load_markdown_skills(skills_dir)
    except Exception as e:
        print(f"Warning: Failed to load markdown skills: {e}")


def cmd_run(args):
    """Run DQ checks on a single table."""
    table_ref = TableRef(
        project=args.project,
        dataset=args.dataset,
        table=args.table,
        layer=args.layer,
    )

    config_dir = Path(args.config_dir or "configs")
    config_loader = ConfigLoader(config_dir)
    resolver = SkillResolver(config_loader)

    print(f"[{datetime.utcnow().isoformat()}] Running DQ checks for {table_ref.full_path}")

    try:
        skills_to_run = resolver.resolve_skills_for_table(table_ref)
        print(f"  Resolved {len(skills_to_run)} skill(s): {[s['skill_name'] for s in skills_to_run]}")

        all_findings = []
        for skill_info in skills_to_run:
            skill_name = skill_info["skill_name"]
            check_config = skill_info["check_config"]

            skill = get_registry().get(skill_name)
            if not skill:
                print(f"  [SKIP] Skill '{skill_name}' not registered")
                continue

            # Python-based skill
            if isinstance(skill, Skill):
                # Validate config
                is_valid, err = skill.validate_config(check_config)
                if not is_valid:
                    print(f"  [ERROR] Skill '{skill_name}' config invalid: {err}")
                    continue

                # Build context and run
                context = resolver.build_skill_context(table_ref, skill_name, check_config)
                findings = skill.run(context)
                print(f"  [{skill_name}] Generated {len(findings)} finding(s)")
                all_findings.extend(findings)

            # Markdown-based skill
            elif isinstance(skill, dict) and "metadata" in skill:
                # For now, markdown skills return placeholder findings
                # Phase 2+ will implement BigQuery execution
                from dq_agent.results.models import Finding, Severity, FindingStatus

                finding = Finding.create(
                    run_id=resolver.resolve_skills_for_table(table_ref)[0].get("run_id", ""),
                    check_type=skill_name,
                    table_ref=table_ref,
                    severity=Severity.INFO,
                    status=FindingStatus.PASS,
                    message=f"Markdown skill '{skill_name}' execution placeholder (Phase 2+)",
                    extra_metadata={"skill_type": "markdown"},
                )
                print(f"  [{skill_name}] Generated placeholder finding (markdown skill)")
                all_findings.append(finding)
            else:
                print(f"  [ERROR] Unknown skill type for '{skill_name}'")
                continue

        # Output findings
        if args.output_format == "json":
            output = {
                "table": table_ref.to_dict(),
                "findings": [f.to_bq_row() for f in all_findings],
                "timestamp": datetime.utcnow().isoformat(),
            }
            print(json.dumps(output, indent=2))
        else:
            # human-readable
            for finding in all_findings:
                status_icon = "✓" if finding.status.value == "pass" else "✗"
                print(
                    f"  {status_icon} [{finding.severity.value}] {finding.check_type}: {finding.message}"
                )

        return 0

    except FileNotFoundError as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"[ERROR] {type(e).__name__}: {e}", file=sys.stderr)
        return 1


def cmd_config_validate(args):
    """Validate DQ configuration YAML files."""
    config_dir = Path(args.config_dir or "configs")

    if not config_dir.exists():
        print(f"[ERROR] Config directory not found: {config_dir}", file=sys.stderr)
        return 1

    config_loader = ConfigLoader(config_dir)
    errors = []

    # Find all YAML files in configs/{layer}/*.yaml
    for layer_dir in ["bronze", "silver", "gold"]:
        layer_path = config_dir / layer_dir
        if not layer_path.exists():
            continue

        for yaml_file in layer_path.glob("*.yaml"):
            table_name = yaml_file.stem
            try:
                # Try to load; this validates the YAML and Pydantic schema
                config_loader.load_table_config(TableRef("_", layer, table_name, layer))
                print(f"✓ {layer}/{table_name}.yaml")
            except Exception as e:
                print(f"✗ {layer}/{table_name}.yaml: {e}")
                errors.append(str(e))

    if errors:
        print(f"\n[ERROR] {len(errors)} config file(s) failed validation", file=sys.stderr)
        return 1

    print("\n[OK] All config files valid")
    return 0


def main():
    """Parse CLI and dispatch to subcommands."""
    register_builtin_skills()

    parser = argparse.ArgumentParser(
        prog="dq-agent",
        description="Data Quality Agent for multi-layer pipelines",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # run command
    run_parser = subparsers.add_parser("run", help="Run DQ checks on a table")
    run_parser.add_argument("--project", required=True, help="GCP project ID")
    run_parser.add_argument("--dataset", required=True, help="BigQuery dataset")
    run_parser.add_argument("--table", required=True, help="Table name")
    run_parser.add_argument("--layer", required=True, choices=["bronze", "silver", "gold"])
    run_parser.add_argument(
        "--config-dir", default="configs", help="Path to configs directory (default: ./configs)"
    )
    run_parser.add_argument(
        "--output-format", choices=["human", "json"], default="human", help="Output format"
    )
    run_parser.set_defaults(func=cmd_run)

    # config command
    config_parser = subparsers.add_parser("config", help="Configuration management")
    config_subparsers = config_parser.add_subparsers(dest="config_cmd", required=True)

    validate_parser = config_subparsers.add_parser("validate", help="Validate all config YAML files")
    validate_parser.add_argument(
        "--config-dir", default="configs", help="Path to configs directory (default: ./configs)"
    )
    validate_parser.set_defaults(func=cmd_config_validate)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())

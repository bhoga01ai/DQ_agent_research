# Data Quality Agent

A scalable, event-driven data quality monitoring system for multi-layer (Bronze/Silver/Gold) data pipelines, built with the Claude Agent SDK.

## Overview

This system operates at three levels:

1. **Deterministic skill dispatch** — fast, config-driven identification of which DQ checks to run per table
2. **Skill execution** — SQL-pushdown checks run in BigQuery (no in-process data loading)
3. **Intelligent failure triage** — Claude Agent SDK-powered root-cause analysis only when checks fail above thresholds

The architecture is cost-optimized for hundreds of tables checked multiple times daily, with Pub/Sub-driven event triggers and Cloud Run ephemeral compute.

## Project Structure

```
src/dq_agent/
  ├── skills/                 # Discrete check implementations
  ├── config/                 # YAML-driven rules-as-code + loaders
  ├── dispatch/               # Deterministic skill resolution
  ├── results/                # Finding models + BQ writer
  ├── alerting/               # Alert sink implementations
  ├── triage/                 # Claude Agent SDK triage agent
  ├── gcp/                    # GCP integration
  ├── services/               # Cloud Run entrypoints
  └── cli.py                  # On-demand CLI

configs/                       # DQ rules (YAML) per table
schemas/                       # Expected schema definitions
tests/                         # Unit and integration tests
infra/                         # Terraform IaC
```

## Phase 1: Core Framework (Current)

**Status:** ✓ Complete — all tests passing

Implemented:
- Skill base class & registry
- Finding/RunManifest models
- Three initial skills: `schema_validation`, `completeness_check`, `uniqueness_duplicate`
- Config loader with YAML-based rules-as-code
- Deterministic skill resolver
- CLI for on-demand execution
- Comprehensive unit tests

Usage:
```bash
uv run dq-agent run --project my-project --dataset silver --table orders_enriched --layer silver

uv run dq-agent config validate --config-dir configs

uv run pytest tests/unit/ -v
```

## Next Steps

- Phase 2: Remaining skills + batch dispatch
- Phase 3: Event-driven Pub/Sub architecture
- Phase 4: Results table + alerting
- Phase 5: Claude Agent SDK triage
- Phase 6: Oracle reconciliation

See `/Users/bhogaai/.claude/plans/i-would-like-to-proud-flamingo.md` for the full architecture plan.

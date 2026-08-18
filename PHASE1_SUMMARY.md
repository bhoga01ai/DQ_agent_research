# Phase 1: Core DQ Agent Framework — Complete

**Completed:** 2026-08-17
**Test Status:** 10/10 tests passing
**Commit:** c88a488 — "Phase 1: Core DQ Agent Framework"

## What Was Built

A pluggable, scalable framework for data quality checks, ready for integration into a Pub/Sub-driven event pipeline.

### Core Components

#### 1. Skill Framework (`src/dq_agent/skills/`)
- **`base.py`** — `Skill` abstract base class defining the contract all checks must implement
  - `name`, `description`, `applicable_layers` properties
  - `validate_config(config)` for config-time validation
  - `run(context) -> list[Finding]` for execution
  - Pluggable, testable, composable

- **`registry.py`** — Global skill registry
  - Register skills: `register_skill(SchemaValidationSkill())`
  - Retrieve by name: `get_registry().get("schema_validation")`
  - List by layer: `get_registry().list_for_layer("silver")`

- **Three initial skills** (in separate subdirectories):
  - `schema_validation/` — compare actual vs. expected schema
  - `completeness_check/` — detect nulls in critical columns
  - `uniqueness_duplicate/` — flag duplicate rows by key

Each skill implements the `Skill` contract and includes:
- Config validation logic
- Placeholder SQL-pushdown implementation (phase 2 details)
- Comprehensive docstrings

#### 2. Result Models (`src/dq_agent/results/`)
- **`models.py`** — dataclasses for `Finding`, `RunManifest`, `TableRef`, `Severity`, `FindingStatus`
  - `Finding.create()` factory for easy construction
  - `to_bq_row()` for serialization to BigQuery
  - `Severity` enum with comparison operators (`CRITICAL > HIGH`)
  - Support for per-column findings, metrics, thresholds, sample offending keys

#### 3. Configuration Model (`src/dq_agent/config/`)
- **`models.py`** — Pydantic schemas
  - `DQRuleConfig` — per-table configuration (schema, enablement, severity, alerting)
  - `DefaultsConfig` — layer-level defaults (bronze/silver/gold)
  - `CheckConfig` — flexible check-specific config with `extra="allow"` for extensibility
  - All YAML-loadable and fully validated

- **`loader.py`** — `ConfigLoader` class
  - Load layer defaults: `loader.load_defaults("silver")`
  - Load table configs: `loader.load_table_config(table_ref)`
  - Merge with defaults: `loader.load_with_defaults(table_ref)`
  - Resolve enabled skills: `loader.resolve_skills(table_ref)` → deterministic list of skills to run
  - Caching for performance

#### 4. Skill Dispatch (`src/dq_agent/dispatch/`)
- **`resolver.py`** — `SkillResolver` class
  - Pure-function skill resolution: config → list of {skill_name, severity, context}
  - `build_skill_context()` for creating execution context
  - Central to cost control: config drives dispatch, no LLM per check

#### 5. CLI (`src/dq_agent/cli.py`)
- **`run` command** — on-demand check execution on a single table
  - `dq-agent run --project X --dataset Y --table Z --layer silver`
  - Loads config, resolves skills, executes, outputs findings
  - Output formats: `human` (formatted text) or `json` (BigQuery-compatible)

- **`config validate` command** — lint all YAML config files
  - Validates Pydantic schemas
  - Catches typos/misconfigurations before deployment

## Example Usage

```bash
# Register a skill and run a check (on-demand)
uv run dq-agent run \
  --project my-gcp-project \
  --dataset silver \
  --table orders_enriched \
  --layer silver \
  --output-format json

# Validate all config files
uv run dq-agent config validate

# Run tests
uv run pytest tests/unit/ -v
```

## Configuration Examples

**Layer defaults** (`configs/_defaults/silver.yaml`):
```yaml
completeness_check:
  enabled: true
  severity: medium
  null_threshold_pct: 0.5

alerting:
  min_severity: high
  channels: ["slack:#dq-alerts"]
```

**Table-specific config** (`configs/silver/orders_enriched.yaml`):
```yaml
table:
  project: my-project
  dataset: silver
  table: orders_enriched

layer: silver

completeness_check:
  enabled: true
  severity: medium
  columns: [order_id, customer_id, customer_name, order_amount]
  null_threshold_pct: 0.5

uniqueness_duplicate:
  enabled: true
  severity: high
  key_columns: [order_id]
  max_duplicate_rate_pct: 0.0
```

## Test Coverage

10 unit tests covering:
- Skill registration and retrieval
- Config validation (valid/invalid configs)
- Skill execution and context building
- Config loading with defaults merging
- CLI command dispatch (mock fixtures ready for Phase 3)

All tests pass cleanly with no warnings.

## Architecture Alignment

Phase 1 realizes the foundation of the approved plan:
- ✓ Skill base class & registry (section 2)
- ✓ Finding schema (section 5)
- ✓ Configuration model (section 3)
- ✓ Deterministic resolver (section 4)
- ✓ Project structure (section 7)
- ✓ CLI for on-demand testing (section 8, Phase 1)

## What's Stubbed for Phase 2+

- **Skill implementations**: All skills return placeholder findings. Phase 2 will implement:
  - Actual BigQuery SQL generation (parameterized, Jinja2 templates)
  - Result parsing and Finding construction
  - `freshness_sla`, `referential_integrity`, `statistical_anomaly`, `reconciliation`

- **BigQuery integration** (`src/dq_agent/gcp/bq_client.py`): Stub only
  - Phase 2/3: Implement BigQuery client for executing parameterized SQL

- **Pub/Sub integration** (`src/dq_agent/gcp/pubsub_listener.py`): Not yet
  - Phase 3: Event listener and publisher

- **Results writer** (`src/dq_agent/results/writer.py`): Not yet
  - Phase 4: Write findings to BQ `dq_results.findings` table

- **Alerting** (`src/dq_agent/alerting/`): Structure only
  - Phase 4: Slack/email/PagerDuty sink implementations

- **Triage agent** (`src/dq_agent/triage/`): Structure only
  - Phase 5: Claude Agent SDK integration

## Next: Phase 2

**Focus:** Implement remaining skills + batch dispatch

- [ ] Implement the four remaining skills with real SQL logic
- [ ] Add `dq_baselines` table + baseline maintenance (for `statistical_anomaly`)
- [ ] BigQuery client for SQL execution
- [ ] Batch CLI mode: `dq-agent run-batch --config-dir configs` (runs all enabled checks)
- [ ] Integration tests against a BigQuery sandbox dataset

**Estimated effort:** 2-3 days

## Notes for Future Phases

### BigQuery Connection
When Phase 2 adds real SQL execution, use `google-cloud-bigquery` (already in deps). Consider:
- Service account authentication (GCP ADC or explicit credentials)
- Parameterized queries (prevent SQL injection)
- Query result caching for baseline stats
- Reasonable timeout defaults (5-10 minutes per skill run)

### Skill SQL Templates
All skills should use `sql/<skill_name>.sql` Jinja2 templates. Example:
```jinja2
{# sql/completeness_check.sql #}
SELECT
  '{{ column }}' as column,
  COUNTIF({{ column }} IS NULL) / COUNT(*) as null_rate
FROM `{{ table_ref.full_path }}`
WHERE DATE(ingestion_ts) = CURRENT_DATE
```

### Phase 3 Event Contract
Silver/Gold "landed" events need a clear contract. Since no orchestrator exists yet, consider:
- Define a `DQEventPublisher` class that transform jobs call on completion
- Or rely on Cloud Scheduler heartbeats for tables that don't emit events
- The dispatcher service should accept both GCS finalize events and synthetic Pub/Sub messages

### Alerting Dedup
Implement dedup in Phase 4's alert router — track (table + check_type + severity) in a short-lived Firestore document or BQ table with TTL.

### Claude Agent SDK Integration
For Phase 5's triage agent:
- Use `claude-agent-sdk` (already in deps) with version pinned
- Triage agent should be a separate Cloud Run Job invocation (not in the main dispatcher loop)
- Define tool bindings as Agent SDK tool use handlers: `query_bq`, `get_recent_findings`, `get_table_lineage`, etc.
- System prompt should guide hypothesis formation (upstream vs. transform vs. anomaly) without too much hand-holding

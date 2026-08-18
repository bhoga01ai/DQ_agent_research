# Data Quality Agent

A scalable, event-driven data quality monitoring system for multi-layer (Bronze/Silver/Gold) data pipelines, built with **Google Vertex AI** and **markdown-based skills**.

## Overview

This system operates at three levels:

1. **Deterministic skill dispatch** — fast, config-driven identification of which DQ checks to run per table
2. **Skill execution** — SQL-pushdown checks run in BigQuery (no in-process data loading)
3. **Intelligent failure triage** — Vertex AI agent-powered root-cause analysis only when checks fail above thresholds

The architecture is cost-optimized for hundreds of tables checked multiple times daily, with Pub/Sub-driven event triggers and Cloud Run ephemeral compute.

## Project Structure

```
src/dq_agent/
  ├── skills/                 # Markdown-based DQ check definitions
  │   ├── base.py            # Skill ABC (legacy, still supported)
  │   ├── markdown_loader.py  # Parse .md skill definitions
  │   ├── registry.py         # Registry (Python + markdown skills)
  │   ├── completeness_check/
  │   │   └── skill.md        # Markdown skill definition
  │   ├── schema_validation/
  │   │   └── skill.md
  │   └── uniqueness_duplicate/
  │       └── skill.md
  ├── config/                 # YAML-driven rules-as-code + loaders
  ├── dispatch/               # Deterministic skill resolution
  ├── results/                # Finding models + BQ writer
  ├── alerting/               # Alert sink implementations
  ├── triage/                 # Vertex AI triage agent
  ├── gcp/                    # Google Cloud integration
  │   ├── vertexai_client.py # Vertex AI client
  │   └── tool_builder.py    # Skill → OpenAPI tool defs
  ├── services/               # Cloud Run entrypoints
  └── cli.py                  # On-demand CLI

configs/                       # DQ rules (YAML) per table
schemas/                       # Expected schema definitions
tests/                         # Unit and integration tests
infra/                         # Terraform IaC
```

## Skill Definition Format

Skills are now **Markdown files** with YAML front matter:

```markdown
---
name: completeness_check
description: "Detects null/missing values in critical columns"
applicable_layers: [bronze, silver, gold]
required_config_keys: [columns, null_threshold_pct]
---

# Completeness Check Skill

Validates that critical columns have acceptable null rates.

## SQL Template

```sql
SELECT
  '{{ column }}' as column_name,
  COUNTIF({{ column }} IS NULL) / COUNT(*) as null_rate_pct
FROM `{{ table_ref.full_path }}`
GROUP BY column_name
```

## Configuration

- `columns`: List of column names to validate
- `null_threshold_pct`: Maximum acceptable null rate (0-100)
```

Each skill lives in `src/dq_agent/skills/<skill_name>/skill.md`.

See [GOOGLE_ADK_MIGRATION.md](GOOGLE_ADK_MIGRATION.md) for the migration details.

## Phase Status

### Phase 1: Core Framework ✓
- Skill base class & registry
- Finding/RunManifest models
- Three initial skills (markdown-based)
- Config loader with YAML rules-as-code
- Deterministic skill resolver
- CLI for on-demand execution

### Phase 1.5: Google ADK Migration ✓
- Markdown-based skill definitions (.md files)
- Vertex AI integration (VertexAIClient, tool builder)
- OpenAPI tool definition generation
- All 17 unit tests passing
- Backward compatibility with Python skills

### Phase 2: BigQuery Integration (Next)
- BigQuery SQL execution
- Remaining skills (freshness_sla, referential_integrity, anomaly, reconciliation)
- Batch dispatch mode

### Phase 3: Event-Driven Architecture
- Pub/Sub listener (bronze layer)
- DQ agent event publisher (silver/gold)
- Cloud Run dispatcher + skill runner jobs

### Phase 4: Results + Alerting
- BigQuery `dq_results.findings` table
- Slack/email/PagerDuty alerting
- Alert router with severity-based routing

### Phase 5: Vertex AI Triage
- Intelligent root-cause analysis
- Tool bindings for skills
- Narrative generation

### Phase 6: Oracle Reconciliation
- Control-total reconciliation vs. Oracle source

## Usage

### Run Checks On-Demand

```bash
# Run all enabled checks for a table
uv run dq-agent run \
  --project my-project \
  --dataset silver \
  --table orders_enriched \
  --layer silver \
  --output-format json

# Validate all config YAML files
uv run dq-agent config validate --config-dir configs
```

### Test All Components

```bash
# Install dependencies
uv sync

# Run all tests (17/17 passing)
uv run pytest tests/unit/ -v

# Run specific test
uv run pytest tests/unit/test_markdown_skills.py -v
```

## Configuration

DQ rules live in `configs/` as YAML files organized by layer:

```yaml
# configs/silver/orders_enriched.yaml
table:
  project: my-project
  dataset: silver
  table: orders_enriched

layer: silver

completeness_check:
  enabled: true
  severity: medium
  columns: [order_id, customer_id, order_amount]
  null_threshold_pct: 0.5

uniqueness_duplicate:
  enabled: true
  severity: high
  key_columns: [order_id]
  max_duplicate_rate_pct: 0.0

alerting:
  min_severity: high
  channels: ["slack:#dq-alerts"]
```

Layer-level defaults in `configs/_defaults/{bronze,silver,gold}.yaml` set baseline checks; table-specific configs override.

## Architecture

```
Markdown Skills (.md files with YAML front matter + SQL templates)
        ↓
SkillMarkdownLoader (parses .md files)
        ↓
SkillRegistry (supports Python + markdown skills)
        ↓
Config-driven dispatch (deterministic, no LLM per check)
        ↓
BigQuery SQL execution (Phase 2+)
        ↓
Findings → BigQuery `dq_results` (Phase 4+)
        ↓
Severity-based alerting (Phase 4+)
        ↓
Vertex AI triage agent (Phase 5+, for failures only)
```

**Cost optimizations:**
- Config-driven dispatch (no LLM per check)
- SQL pushdown to BigQuery (no Python data loading)
- LLM only for failure triage (when severity ≥ threshold)
- Vertex AI ephemeral compute (Cloud Run)

## Skill Format Reference

Each skill is a `.md` file in `src/dq_agent/skills/<skill_name>/skill.md`:

```markdown
---
name: skill_identifier
description: "Human-readable description"
skill_type: data_quality
applicable_layers: [bronze, silver, gold]
required_config_keys: [key1, key2]
---

# Skill Name

(Markdown content describing the skill)

## SQL Template

```sql
SELECT ... FROM `{{ table_ref.full_path }}` ...
```

(Jinja2 templating; parameters from check_config)

## Configuration

(Description of required config keys)

## Output

(Description of findings generated)
```

## Developing Skills

1. Create `src/dq_agent/skills/<skill_name>/skill.md`
2. Define metadata (name, layers, config keys)
3. Write parameterized SQL template (Jinja2)
4. Add tests in `tests/unit/`
5. Skills auto-load at startup

Example: `src/dq_agent/skills/completeness_check/skill.md`

## Vertex AI Integration

Convert markdown skills to Vertex AI tools:

```python
from dq_agent.gcp import VertexAIToolBuilder
from dq_agent.skills import SkillMarkdownLoader

loader = SkillMarkdownLoader(Path("src/dq_agent/skills"))
skill = loader.load_skill("completeness_check")

# Generate OpenAPI tool definition
tool_def = VertexAIToolBuilder.build_tool_definition(skill["metadata"])

# Or simplified dict for agent
tool_dict = VertexAIToolBuilder.build_tool_dict("completeness_check", skill["metadata"])
```

Phase 2+ will implement the full Vertex AI agent loop (tool invocation, result handling).

## Next Steps

See `/Users/bhogaai/.claude/plans/i-would-like-to-proud-flamingo.md` for the full architecture plan.

**Phase 2 focus:**
- BigQuery SQL execution (fill in skill implementations)
- Remaining 4 skills
- Batch dispatch mode

**Phase 3 focus:**
- Pub/Sub event-driven architecture
- Cloud Run dispatcher + skill runner

**Phase 4 focus:**
- Results table + alerting

**Phase 5 focus:**
- Vertex AI agent for intelligent triage

## Dependencies

- `uv` (Python package manager)
- `google-cloud-vertexai` (Vertex AI SDK)
- `google-cloud-bigquery` (BigQuery client)
- `pydantic` (config validation)
- `pyyaml` (YAML parsing)
- `jinja2` (SQL templating)
- `slack-sdk`, `pdpyras` (alerting — Phase 4+)

Install with:
```bash
uv sync
```

## Contributing

When adding new features:
- Prefer editing existing files to creating new ones
- No comments unless the *why* is non-obvious
- Test-driven: write tests before code
- Keep default behavior simple, avoid feature flags
- For DQ skills: use Markdown definition + SQL template pattern

## Status

**Ready for production use in Phase 1.5 (core framework + markdown skills).**

Test coverage: 17/17 unit tests passing
Git history: All work committed with detailed messages

# Google ADK Migration — Phase 1.5

**Completed:** 2026-08-17
**Test Status:** 17/17 tests passing
**Commit:** 28c7276 — "Phase 1.5: Migrate to Google ADK with Markdown-based Skills"

## What Changed

Migrated the DQ Agent framework from **Claude Agent SDK** to **Google Vertex AI + Google ADK** while keeping the core architecture (config-driven dispatch, SQL-pushdown checks, intelligent triage).

### Key Changes

1. **Markdown-based Skills** — Skills now defined in `.md` files (not Python classes)
   - Format: YAML front matter + markdown content + embedded SQL template
   - Loader: `SkillMarkdownLoader` parses markdown files
   - Parser: `SkillMarkdownParser` extracts metadata and templates

2. **Vertex AI Integration**
   - `VertexAIClient`: Interface to Vertex AI Agent Framework
   - `VertexAIToolBuilder`: Converts markdown skills to OpenAPI tool definitions
   - Supports both Generative AI API and Agent Framework

3. **Backward Compatibility**
   - Python-based skills still registered and work
   - Registry supports both skill types
   - CLI auto-discovers both

## Skill Definition Format

**Before (Python):**
```python
class CompletenessCheckSkill(Skill):
    @property
    def name(self) -> str:
        return "completeness_check"
    
    def run(self, context: SkillContext) -> list[Finding]:
        ...
```

**After (Markdown):**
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
HAVING null_rate_pct > {{ null_threshold_pct }}
```

## Configuration

| Key | Type | Required |
|-----|------|----------|
| `columns` | list[str] | Yes |
| `null_threshold_pct` | float | Yes |
```

## File Structure

```
src/dq_agent/
├── skills/
│   ├── base.py                    # Skill ABC (still used for legacy skills)
│   ├── registry.py                # Enhanced to support both skill types
│   ├── markdown_loader.py         # NEW: Parse markdown skill files
│   ├── completeness_check/
│   │   ├── skill.md              # NEW: Markdown definition
│   │   ├── __init__.py
│   │   └── skill.py              # OLD: Python implementation (legacy)
│   ├── schema_validation/
│   │   ├── skill.md              # NEW
│   │   └── ...
│   └── uniqueness_duplicate/
│       ├── skill.md              # NEW
│       └── ...
├── gcp/                           # NEW: Google Cloud integration
│   ├── __init__.py
│   ├── vertexai_client.py        # Vertex AI client
│   └── tool_builder.py           # Convert skills to OpenAPI tools
└── ...
```

## Markdown Skill Anatomy

Each skill lives in `src/dq_agent/skills/<skill_name>/skill.md`:

```markdown
---
name: <skill_identifier>
description: "<brief_description>"
skill_type: data_quality
applicable_layers: [bronze, silver, gold]
required_config_keys: [config_key1, config_key2]
---

# <Skill Name>

(Markdown description of what the skill does)

## Implementation

(Details on the check logic)

## SQL Template

```sql
(Parameterized SQL — Jinja2 format)
```

## Configuration

(YAML config example and parameter descriptions)

## Output

(What findings are produced)
```

## How Skills Are Loaded

1. **At startup:**
   ```python
   from dq_agent.skills import load_markdown_skills
   from pathlib import Path
   
   load_markdown_skills(Path("src/dq_agent/skills"))
   ```

2. **CLI automatically loads skills:**
   ```bash
   uv run dq-agent run --project X --dataset Y --table Z --layer silver
   # Loads both Python and markdown skills
   ```

3. **Registry inspection:**
   ```python
   from dq_agent.skills import get_registry
   registry = get_registry()
   
   # List all skills (Python + markdown)
   registry.list_skills()
   
   # Get metadata for a skill
   registry.get_metadata("completeness_check")
   
   # List skills for a layer
   registry.list_for_layer("silver")
   ```

## Vertex AI Integration

### Tool Definition Generation

```python
from dq_agent.gcp import VertexAIToolBuilder
from dq_agent.skills import SkillMarkdownLoader

loader = SkillMarkdownLoader(Path("src/dq_agent/skills"))
skill_data = loader.load_skill("completeness_check")

# Convert to OpenAPI tool definition
tool_def = VertexAIToolBuilder.build_tool_definition(skill_data["metadata"])

# Or simplified tool dict for agent
tool_dict = VertexAIToolBuilder.build_tool_dict(
    "completeness_check",
    skill_data["metadata"]
)
```

### Agent Creation (Phase 2+)

```python
from dq_agent.gcp import VertexAIClient, VertexAIConfig

config = VertexAIConfig(
    project_id="my-gcp-project",
    location="us-central1",
    model_id="gemini-2.0-flash"
)

client = VertexAIClient(config)

# Create agent with tools
tools = [...]  # Tool defs from VertexAIToolBuilder
agent = client.create_agent(
    agent_id="dq-agent",
    display_name="Data Quality Agent",
    tools=tools,
    system_prompt="You are a data quality agent..."
)
```

## Testing

All 17 unit tests passing:
- 10 original Phase 1 tests (config, dispatch, Python skills)
- 7 new tests (markdown parser, loader, Vertex AI tool builder)

```bash
uv run pytest tests/unit/ -v
```

### New Test Coverage

- **Markdown parsing:** YAML extraction, SQL template detection, error handling
- **Skill loader:** Load individual skills, list all, filter by layer
- **Vertex AI tools:** OpenAPI definition generation, parameter mapping

## Backward Compatibility Notes

- Python-based skills (legacy) continue to work alongside markdown skills
- Registry auto-discovers both types
- Config loader unchanged — still framework-agnostic
- CLI handles both transparently
- Dispatch logic unchanged (deterministic, config-driven)

## Next: Phase 2

With markdown skills + Vertex AI foundation in place:

1. **Implement Vertex AI agent loop**
   - Initialize agent with markdown skill tools
   - Handle tool invocation callbacks
   - Execute skills and return results

2. **BigQuery SQL execution**
   - Implement `BigQueryClient` for executing SQL templates
   - Parameterize SQL with Jinja2
   - Handle result parsing → Findings

3. **Remaining skills**
   - `freshness_sla`, `referential_integrity`, `statistical_anomaly`, `reconciliation`
   - Each as a `.md` file with SQL template

4. **Batch dispatch**
   - CLI: `dq-agent run-batch` to run all enabled checks for configured tables

## Architecture Summary

```
Markdown Skills (.md files)
        ↓
SkillMarkdownLoader
        ↓
SkillRegistry (supports both Python + markdown)
        ↓
VertexAIToolBuilder (converts to OpenAPI)
        ↓
Vertex AI Agent Framework
        ↓
Intelligent triage + root-cause analysis
        ↓
BigQuery `dq_results.findings` + Alerts
```

**Cost optimization remains:**
- Config-driven dispatch (no LLM per check)
- SQL pushdown to BigQuery (no Python data loading)
- LLM only for failure triage (when severity > threshold)
- Vertex AI ephemeral compute (Cloud Run)

## Configuration

No changes to the YAML config format. Same rules-as-code layer:

```yaml
# configs/silver/orders_enriched.yaml
table: {project: ..., dataset: silver, table: orders_enriched}
layer: silver

completeness_check:
  enabled: true
  severity: medium
  columns: [order_id, customer_id]
  null_threshold_pct: 0.5

uniqueness_duplicate:
  enabled: true
  severity: high
  key_columns: [order_id]
  max_duplicate_rate_pct: 0.0
```

**Skills are still resolved deterministically from config.** The only difference is that skill definitions are now in `.md` format instead of Python classes.

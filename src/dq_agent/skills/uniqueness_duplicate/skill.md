---
name: uniqueness_duplicate
description: "Detects duplicate rows based on key column(s)"
skill_type: data_quality
applicable_layers:
  - bronze
  - silver
  - gold
required_config_keys:
  - key_columns
  - max_duplicate_rate_pct
---

# Uniqueness/Duplicate Detection Skill

Identifies rows with duplicate key values. Critical for ensuring primary key/uniqueness constraints are respected.

## What It Does

Executes a BigQuery query to find rows where key column(s) appear more than once. Counts total duplicates and calculates duplicate rate. Samples up to 10 offending key combinations.

## SQL Template

```sql
WITH duplicates AS (
  SELECT
    {{ key_columns_joined }},
    COUNT(*) as occurrence_count
  FROM `{{ table_ref.full_path }}`
  GROUP BY {{ key_columns_joined }}
  HAVING COUNT(*) > 1
)
SELECT
  {{ key_columns_joined }},
  occurrence_count,
  (SELECT COUNT(*) FROM duplicates) as total_duplicate_groups,
  (SELECT COUNT(*) FROM `{{ table_ref.full_path }}`) as total_rows
FROM duplicates
LIMIT 10
```

## Configuration

| Key | Type | Required | Description |
|-----|------|----------|-------------|
| `key_columns` | list[str] | Yes | Column(s) that should be unique (single or composite key) |
| `max_duplicate_rate_pct` | float | Yes | Maximum acceptable duplicate rate (0-100) |

## Example Config

```yaml
uniqueness_duplicate:
  enabled: true
  severity: high
  key_columns: [order_id]
  max_duplicate_rate_pct: 0.0

# For composite keys:
uniqueness_duplicate:
  enabled: true
  severity: high
  key_columns: [customer_id, order_date]
  max_duplicate_rate_pct: 0.1
```

## Output

Generates Findings:
- `metric_name`: "duplicate_rate_pct" or "duplicate_count"
- `metric_value`: Percentage or count of duplicates
- `threshold_value`: Configured max_duplicate_rate_pct
- `threshold_op`: "<="
- `sample_offending_keys`: Up to 10 sample duplicate key combinations
- `status`: "FAIL" if duplicate_rate_pct > threshold, "PASS" otherwise

## Applicable Layers

- Bronze: Detects upstream duplication (should match Oracle source)
- Silver: Flags join fan-outs or aggregation errors
- Gold: Enforces business-layer uniqueness constraints

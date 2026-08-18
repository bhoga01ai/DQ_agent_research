---
name: completeness_check
description: "Detects null/missing values in critical columns"
skill_type: data_quality
applicable_layers:
  - bronze
  - silver
  - gold
required_config_keys:
  - columns
  - null_threshold_pct
---

# Completeness Check Skill

Validates that critical columns have acceptable null rates. Identifies missing or null values that may indicate data quality issues.

## What It Does

Executes a BigQuery query to count null values per column and compares against a configured threshold. Flags columns exceeding the threshold as failures.

## SQL Template

```sql
SELECT
  '{{ column }}' as column_name,
  COUNTIF({{ column }} IS NULL) as null_count,
  COUNT(*) as total_count,
  ROUND(COUNTIF({{ column }} IS NULL) / COUNT(*) * 100, 2) as null_rate_pct
FROM `{{ table_ref.full_path }}`
WHERE DATE(CURRENT_TIMESTAMP()) = CURRENT_DATE()
GROUP BY column_name
HAVING null_rate_pct > {{ null_threshold_pct }}
```

## Configuration

| Key | Type | Required | Description |
|-----|------|----------|-------------|
| `columns` | list[str] | Yes | Column names to validate for nulls |
| `null_threshold_pct` | float | Yes | Maximum acceptable null rate (0-100) |

## Example Config

```yaml
completeness_check:
  enabled: true
  severity: medium
  columns: [order_id, customer_id, order_amount]
  null_threshold_pct: 0.5
```

## Output

Generates one Finding per column exceeding threshold:
- `metric_name`: "null_rate_pct"
- `metric_value`: Actual null rate
- `threshold_value`: Configured threshold
- `threshold_op`: ">="
- `status`: "FAIL" if null_rate_pct >= threshold, "PASS" otherwise

## Applicable Layers

- Bronze: Raw ingested data
- Silver: After joins/transformations (often stricter thresholds)
- Gold: Business-consumption layer (typically 0% null)

---
name: schema_validation
description: "Compares actual table schema against expected schema definition"
skill_type: data_quality
applicable_layers:
  - bronze
  - silver
  - gold
required_config_keys:
  - expected_schema_ref
---

# Schema Validation Skill

Validates that a table's actual schema matches the expected schema definition. Detects missing columns, extra columns, and type mismatches.

## What It Does

Queries BigQuery `INFORMATION_SCHEMA.COLUMNS` to retrieve actual table schema and compares against an expected schema definition (JSON file). Flags:
- Missing columns (in expected but not actual)
- Extra columns (in actual but not expected)
- Type mismatches (actual type != expected type)

## SQL Template

```sql
SELECT
  column_name,
  ordinal_position,
  data_type,
  is_nullable
FROM `{{ table_ref.dataset_path }}.INFORMATION_SCHEMA.COLUMNS`
WHERE table_name = '{{ table_ref.table }}'
ORDER BY ordinal_position
```

## Configuration

| Key | Type | Required | Description |
|-----|------|----------|-------------|
| `expected_schema_ref` | str | Yes | Path to expected schema JSON file (e.g. `schemas/bronze/orders.json`) |

## Expected Schema Format

```json
{
  "columns": [
    {
      "name": "order_id",
      "type": "INT64",
      "nullable": false
    },
    {
      "name": "customer_id",
      "type": "INT64",
      "nullable": false
    },
    {
      "name": "order_amount",
      "type": "NUMERIC",
      "nullable": true
    }
  ]
}
```

## Example Config

```yaml
schema_validation:
  enabled: true
  severity: high
  expected_schema_ref: "schemas/bronze/orders_raw.json"
```

## Output

Generates one Finding per schema mismatch:
- `column_name`: Name of mismatched column (if applicable)
- `message`: Description of the mismatch (e.g., "Column 'deleted_at' missing" or "Type mismatch: expected STRING, got INT64")
- `status`: "FAIL" if any mismatch, "PASS" if schema matches exactly

## Applicable Layers

- Bronze: Critical — validates raw data matches ingest contract
- Silver: Ensures transforms produce expected schema
- Gold: Validates business layer schema before handoff to consumers

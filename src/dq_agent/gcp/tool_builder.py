"""Convert markdown skills to Vertex AI OpenAPI tool definitions."""

from typing import Any


class VertexAIToolBuilder:
    """Build OpenAPI tool definitions from markdown skills."""

    @staticmethod
    def build_tool_definition(skill_metadata: dict[str, Any]) -> dict[str, Any]:
        """
        Convert a skill's metadata to a Vertex AI OpenAPI tool definition.

        Args:
            skill_metadata: Metadata dict from SkillMarkdownParser

        Returns:
            OpenAPI tool definition suitable for Vertex AI
        """
        name = skill_metadata.get("name", "unknown_skill")
        description = skill_metadata.get("description", "")
        required_config_keys = skill_metadata.get("required_config_keys", [])

        # Build input schema based on required config keys
        properties = {
            "project": {
                "type": "string",
                "description": "GCP project ID",
            },
            "dataset": {
                "type": "string",
                "description": "BigQuery dataset name",
            },
            "table": {
                "type": "string",
                "description": "Table name",
            },
            "layer": {
                "type": "string",
                "enum": ["bronze", "silver", "gold"],
                "description": "Data layer",
            },
        }

        # Add skill-specific config parameters
        for key in required_config_keys:
            if key == "columns":
                properties[key] = {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of column names",
                }
            elif key == "null_threshold_pct":
                properties[key] = {
                    "type": "number",
                    "description": "Null threshold as percentage (0-100)",
                }
            elif key == "max_duplicate_rate_pct":
                properties[key] = {
                    "type": "number",
                    "description": "Maximum acceptable duplicate rate (0-100)",
                }
            elif key == "expected_schema_ref":
                properties[key] = {
                    "type": "string",
                    "description": "Path to expected schema definition (e.g., schemas/bronze/orders.json)",
                }
            elif key == "key_columns":
                properties[key] = {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Key column(s) for uniqueness check",
                }
            else:
                properties[key] = {
                    "type": "string",
                    "description": f"Configuration parameter: {key}",
                }

        return {
            "openapi": "3.0.0",
            "info": {
                "title": name,
                "version": "1.0.0",
                "description": description,
            },
            "paths": {
                "/execute": {
                    "post": {
                        "operationId": f"run_{name}",
                        "summary": description,
                        "requestBody": {
                            "required": True,
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": properties,
                                        "required": ["project", "dataset", "table", "layer"]
                                        + required_config_keys,
                                    }
                                }
                            },
                        },
                        "responses": {
                            "200": {
                                "description": "Skill execution result",
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "type": "object",
                                            "properties": {
                                                "findings": {
                                                    "type": "array",
                                                    "items": {
                                                        "type": "object",
                                                        "properties": {
                                                            "check_type": {"type": "string"},
                                                            "table_name": {"type": "string"},
                                                            "severity": {
                                                                "enum": ["info", "low", "medium", "high", "critical"]
                                                            },
                                                            "status": {
                                                                "enum": ["pass", "fail", "error", "skipped"]
                                                            },
                                                            "message": {"type": "string"},
                                                        },
                                                    },
                                                }
                                            },
                                        }
                                    }
                                },
                            }
                        },
                    }
                }
            },
        }

    @staticmethod
    def build_tool_dict(skill_name: str, skill_metadata: dict[str, Any]) -> dict[str, Any]:
        """
        Build a simplified tool dict for Vertex AI Agent Framework.

        Returns a dict suitable for passing to Vertex AI agent as a tool.
        """
        return {
            "name": skill_name,
            "description": skill_metadata.get("description", ""),
            "parameters": {
                "type": "object",
                "properties": {
                    "project": {"type": "string", "description": "GCP project ID"},
                    "dataset": {"type": "string", "description": "BigQuery dataset"},
                    "table": {"type": "string", "description": "Table name"},
                    "layer": {
                        "type": "string",
                        "enum": ["bronze", "silver", "gold"],
                        "description": "Data layer",
                    },
                },
                "required": ["project", "dataset", "table", "layer"],
            },
        }

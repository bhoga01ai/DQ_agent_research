"""Pydantic models for DQ rules-as-code configuration."""

from typing import Optional, Any
from pydantic import BaseModel, Field, ConfigDict


class TableConfig(BaseModel):
    """Reference to the table being checked."""
    project: str
    dataset: str
    table: str


class CheckConfig(BaseModel):
    """Base configuration for a DQ check."""
    model_config = ConfigDict(extra="allow")

    enabled: bool = True
    severity: str = Field(default="medium", pattern="^(info|low|medium|high|critical)$")


class AlertingConfig(BaseModel):
    """Alert routing configuration."""
    min_severity: str = Field(default="high", pattern="^(info|low|medium|high|critical)$")
    channels: list = Field(default_factory=list)  # e.g. ["slack:#dq-alerts", "pagerduty:dq-oncall"]


class UpstreamConfig(BaseModel):
    """References to upstream tables for cross-layer checks."""
    bronze_table: Optional[TableConfig] = None
    silver_table: Optional[TableConfig] = None


class DQRuleConfig(BaseModel):
    """Complete DQ configuration for one table."""
    model_config = ConfigDict(extra="forbid")

    table: TableConfig
    layer: str = Field(pattern="^(bronze|silver|gold)$")
    upstream: Optional[UpstreamConfig] = None

    # Check configurations - all optional but can be extended
    schema_validation: Optional[CheckConfig] = None
    completeness_check: Optional[CheckConfig] = None
    freshness_sla: Optional[CheckConfig] = None
    uniqueness_duplicate: Optional[CheckConfig] = None
    referential_integrity: Optional[CheckConfig] = None
    statistical_anomaly: Optional[CheckConfig] = None
    reconciliation: Optional[CheckConfig] = None

    alerting: AlertingConfig = Field(default_factory=AlertingConfig)


class DefaultsConfig(BaseModel):
    """Layer-level default checks."""
    model_config = ConfigDict(extra="forbid")

    schema_validation: Optional[CheckConfig] = None
    completeness_check: Optional[CheckConfig] = None
    freshness_sla: Optional[CheckConfig] = None
    uniqueness_duplicate: Optional[CheckConfig] = None
    referential_integrity: Optional[CheckConfig] = None
    statistical_anomaly: Optional[CheckConfig] = None
    reconciliation: Optional[CheckConfig] = None

    alerting: AlertingConfig = Field(default_factory=AlertingConfig)

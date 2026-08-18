"""Data models for DQ findings and run artifacts."""

from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from enum import Enum
from typing import Optional, Any
from uuid import uuid4


class Severity(str, Enum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

    @classmethod
    def from_string(cls, s: str) -> "Severity":
        try:
            return cls(s.lower())
        except ValueError:
            raise ValueError(f"Unknown severity: {s}")

    def __ge__(self, other: "Severity") -> bool:
        order = [self.INFO, self.LOW, self.MEDIUM, self.HIGH, self.CRITICAL]
        return order.index(self) >= order.index(other)

    def __gt__(self, other: "Severity") -> bool:
        order = [self.INFO, self.LOW, self.MEDIUM, self.HIGH, self.CRITICAL]
        return order.index(self) > order.index(other)

    def __le__(self, other: "Severity") -> bool:
        return not self > other

    def __lt__(self, other: "Severity") -> bool:
        return not self >= other


class FindingStatus(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    ERROR = "error"
    SKIPPED = "skipped"


@dataclass
class TableRef:
    """Reference to a table (dataset.table in a project)."""
    project: str
    dataset: str
    table: str
    layer: str  # "bronze", "silver", "gold"

    @property
    def full_path(self) -> str:
        return f"{self.project}.{self.dataset}.{self.table}"

    @property
    def dataset_path(self) -> str:
        return f"{self.project}.{self.dataset}"

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Finding:
    """A single DQ finding from a skill execution."""
    finding_id: str
    run_id: str
    check_type: str
    table_ref: TableRef
    severity: Severity
    status: FindingStatus
    metric_name: Optional[str] = None
    metric_value: Optional[float] = None
    threshold_value: Optional[float] = None
    threshold_op: Optional[str] = None  # "<=", ">=", "==", "<", ">", "!="
    column_name: Optional[str] = None
    sample_offending_keys: list[str] = field(default_factory=list)
    message: str = ""
    check_started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    check_completed_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    source_event_ts: Optional[datetime] = None
    skill_version: str = "0.1.0"
    event_id: Optional[str] = None
    extra_metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def create(
        cls,
        run_id: str,
        check_type: str,
        table_ref: TableRef,
        severity: Severity,
        status: FindingStatus,
        message: str = "",
        metric_name: Optional[str] = None,
        metric_value: Optional[float] = None,
        threshold_value: Optional[float] = None,
        threshold_op: Optional[str] = None,
        column_name: Optional[str] = None,
        sample_offending_keys: Optional[list[str]] = None,
        extra_metadata: Optional[dict[str, Any]] = None,
    ) -> "Finding":
        """Create a Finding with defaults."""
        return cls(
            finding_id=str(uuid4()),
            run_id=run_id,
            check_type=check_type,
            table_ref=table_ref,
            severity=severity,
            status=status,
            metric_name=metric_name,
            metric_value=metric_value,
            threshold_value=threshold_value,
            threshold_op=threshold_op,
            column_name=column_name,
            sample_offending_keys=sample_offending_keys or [],
            message=message,
            extra_metadata=extra_metadata or {},
        )

    def to_bq_row(self) -> dict[str, Any]:
        """Convert to BigQuery row format."""
        return {
            "finding_id": self.finding_id,
            "run_id": self.run_id,
            "event_id": self.event_id,
            "check_type": self.check_type,
            "skill_version": self.skill_version,
            "project": self.table_ref.project,
            "dataset": self.table_ref.dataset,
            "table_name": self.table_ref.table,
            "layer": self.table_ref.layer,
            "column_name": self.column_name,
            "severity": self.severity.value,
            "status": self.status.value,
            "metric_name": self.metric_name,
            "metric_value": self.metric_value,
            "threshold_value": self.threshold_value,
            "threshold_op": self.threshold_op,
            "sample_offending_keys": self.sample_offending_keys,
            "message": self.message,
            "check_started_at": self.check_started_at.isoformat(),
            "check_completed_at": self.check_completed_at.isoformat(),
            "source_event_ts": self.source_event_ts.isoformat() if self.source_event_ts else None,
            "extra_metadata": self.extra_metadata,
        }


@dataclass
class RunManifest:
    """Records what DQ checks ran for a given event/table."""
    run_id: str
    table_ref: TableRef
    layer: str
    trigger_source: str  # "gcs-finalize", "scheduled", "manual"
    skills_dispatched: list[str] = field(default_factory=list)
    skills_completed: list[str] = field(default_factory=list)
    overall_status: str = "pending"  # "pending", "running", "completed", "failed"
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None

    def to_bq_row(self) -> dict[str, Any]:
        """Convert to BigQuery row format."""
        return {
            "run_id": self.run_id,
            "project": self.table_ref.project,
            "dataset": self.table_ref.dataset,
            "table_name": self.table_ref.table,
            "layer": self.layer,
            "trigger_source": self.trigger_source,
            "skills_dispatched": self.skills_dispatched,
            "skills_completed": self.skills_completed,
            "overall_status": self.overall_status,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "error_message": self.error_message,
        }

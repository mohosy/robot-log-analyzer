"""Core data types for log analysis."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional
import time


class LogLevel(Enum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARN = "WARN"
    ERROR = "ERROR"
    FATAL = "FATAL"


class Subsystem(Enum):
    NAVIGATION = "navigation"
    LOCALIZATION = "localization"
    PERCEPTION = "perception"
    PLANNING = "planning"
    CONTROL = "control"
    IMU = "imu"
    LIDAR = "lidar"
    ODOMETRY = "odometry"
    STATE_MACHINE = "state_machine"
    SAFETY = "safety"
    POWER = "power"
    COMMS = "comms"
    UNKNOWN = "unknown"


class Severity(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class LogEntry:
    """Single parsed log entry."""
    timestamp: float
    level: LogLevel
    subsystem: Subsystem
    message: str
    fields: Dict[str, Any] = field(default_factory=dict)
    raw: str = ""
    line_number: int = 0
    source_file: str = ""

    def get_field(self, key: str, default=None):
        return self.fields.get(key, default)


@dataclass
class TimeWindow:
    """A time window for analysis."""
    start: float
    end: float

    @property
    def duration(self):
        return self.end - self.start

    def contains(self, t: float) -> bool:
        return self.start <= t <= self.end


@dataclass
class Anomaly:
    """Detected anomaly in log data."""
    anomaly_type: str
    severity: Severity
    timestamp: float
    subsystem: Subsystem
    description: str
    evidence: List[LogEntry] = field(default_factory=list)
    context: Dict[str, Any] = field(default_factory=dict)

    def summary(self) -> str:
        return f"[{self.severity.value}] {self.anomaly_type}: {self.description}"


@dataclass
class FailureEvent:
    """Classified failure event."""
    failure_id: str
    failure_type: str
    severity: Severity
    root_cause: str
    timestamp: float
    duration: float = 0.0
    subsystems_affected: List[Subsystem] = field(default_factory=list)
    anomalies: List[Anomaly] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    context: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TriageReport:
    """Complete triage report for a log session."""
    session_id: str
    start_time: float = 0.0
    end_time: float = 0.0
    total_entries: int = 0
    anomaly_count: int = 0
    failure_count: int = 0
    failures: List[FailureEvent] = field(default_factory=list)
    anomalies: List[Anomaly] = field(default_factory=list)
    subsystem_health: Dict[str, str] = field(default_factory=dict)
    timeline: List[Dict] = field(default_factory=list)
    summary: str = ""

"""Tests for core types."""
import pytest
from rla.core.types import LogEntry, LogLevel, Subsystem, Severity, Anomaly, FailureEvent, TriageReport, TimeWindow


class TestLogEntry:
    def test_create(self):
        e = LogEntry(timestamp=1.0, level=LogLevel.INFO, subsystem=Subsystem.IMU, message="test")
        assert e.timestamp == 1.0
        assert e.level == LogLevel.INFO

    def test_get_field(self):
        e = LogEntry(timestamp=1.0, level=LogLevel.INFO, subsystem=Subsystem.IMU,
                     message="test", fields={"x": 1.0})
        assert e.get_field("x") == 1.0
        assert e.get_field("y", 0) == 0

    def test_default_fields(self):
        e = LogEntry(timestamp=0, level=LogLevel.DEBUG, subsystem=Subsystem.UNKNOWN, message="")
        assert e.fields == {}
        assert e.raw == ""
        assert e.line_number == 0


class TestTimeWindow:
    def test_duration(self):
        w = TimeWindow(start=1.0, end=5.0)
        assert w.duration == 4.0

    def test_contains(self):
        w = TimeWindow(start=1.0, end=5.0)
        assert w.contains(3.0)
        assert not w.contains(6.0)
        assert w.contains(1.0)
        assert w.contains(5.0)


class TestAnomaly:
    def test_summary(self):
        a = Anomaly(anomaly_type="spike", severity=Severity.HIGH, timestamp=1.0,
                    subsystem=Subsystem.IMU, description="big spike")
        assert "spike" in a.summary()
        assert "high" in a.summary()


class TestSeverity:
    def test_values(self):
        assert Severity.LOW.value == "low"
        assert Severity.CRITICAL.value == "critical"


class TestSubsystem:
    def test_values(self):
        assert Subsystem.IMU.value == "imu"
        assert Subsystem.LIDAR.value == "lidar"
        assert Subsystem.UNKNOWN.value == "unknown"

"""Tests for safety anomaly detection."""
import pytest
from rla.core.types import LogEntry, LogLevel, Subsystem, Severity
from rla.core.config import AnalyzerConfig
from rla.detectors.safety_detector import SafetyAnomalyDetector


class TestSafetyDetector:
    def setup_method(self):
        self.config = AnalyzerConfig()
        self.detector = SafetyAnomalyDetector(self.config)

    def test_collision_proximity(self):
        entries = [
            LogEntry(timestamp=1.0, level=LogLevel.WARN, subsystem=Subsystem.SAFETY,
                     message="obstacle", fields={"min_obstacle_dist": 0.1}),
        ]
        anomalies = self.detector.detect(entries)
        collision = [a for a in anomalies if a.anomaly_type == "collision_proximity"]
        assert len(collision) == 1
        assert collision[0].severity in (Severity.HIGH, Severity.CRITICAL)

    def test_body_tilt(self):
        entries = [
            LogEntry(timestamp=1.0, level=LogLevel.DEBUG, subsystem=Subsystem.IMU,
                     message="orientation", fields={"roll": 1.5, "pitch": 0.0}),
        ]
        anomalies = self.detector.detect(entries)
        tilt = [a for a in anomalies if a.anomaly_type == "excessive_tilt"]
        assert len(tilt) == 1

    def test_localization_loss(self):
        entries = [
            LogEntry(timestamp=1.0, level=LogLevel.WARN, subsystem=Subsystem.LOCALIZATION,
                     message="high uncertainty", fields={"uncertainty": 10.0}),
        ]
        anomalies = self.detector.detect(entries)
        loc = [a for a in anomalies if a.anomaly_type == "localization_loss"]
        assert len(loc) == 1

    def test_error_burst(self):
        entries = [
            LogEntry(timestamp=1.0 + i * 0.1, level=LogLevel.ERROR,
                     subsystem=Subsystem.CONTROL, message=f"error {i}")
            for i in range(10)
        ]
        anomalies = self.detector.detect(entries)
        bursts = [a for a in anomalies if a.anomaly_type == "error_burst"]
        assert len(bursts) == 1

    def test_no_safety_issues(self):
        entries = [
            LogEntry(timestamp=1.0, level=LogLevel.DEBUG, subsystem=Subsystem.IMU,
                     message="ok", fields={"roll": 0.1, "pitch": 0.1}),
        ]
        anomalies = self.detector.detect(entries)
        assert len(anomalies) == 0

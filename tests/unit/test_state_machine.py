"""Tests for state machine detector."""
import pytest
from rla.core.types import LogEntry, LogLevel, Subsystem
from rla.core.config import AnalyzerConfig
from rla.detectors.state_machine_detector import StateMachineDetector


class TestStateMachineDetector:
    def setup_method(self):
        self.config = AnalyzerConfig(max_state_duration=10.0)
        self.detector = StateMachineDetector(self.config)

    def test_no_state_entries(self):
        entries = [
            LogEntry(timestamp=1.0, level=LogLevel.DEBUG, subsystem=Subsystem.IMU, message="test"),
        ]
        anomalies = self.detector.detect(entries)
        assert len(anomalies) == 0

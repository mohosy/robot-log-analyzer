"""Tests for root cause analysis."""
import pytest
from rla.core.types import FailureEvent, Severity, Subsystem
from rla.classifiers.root_cause import RootCauseAnalyzer, CAUSAL_GRAPH


class TestRootCauseAnalyzer:
    def setup_method(self):
        self.analyzer = RootCauseAnalyzer(time_window=5.0)

    def test_single_failure(self):
        failures = [
            FailureEvent(failure_id="f1", failure_type="sensor_failure",
                         severity=Severity.HIGH, root_cause="LiDAR dropout",
                         timestamp=1.0, subsystems_affected=[Subsystem.LIDAR]),
        ]
        roots = self.analyzer.analyze(failures)
        assert len(roots) == 1
        assert "lidar" in roots[0].description.lower()

    def test_cascade(self):
        failures = [
            FailureEvent(failure_id="f1", failure_type="sensor_failure",
                         severity=Severity.HIGH, root_cause="LiDAR dropout",
                         timestamp=1.0, subsystems_affected=[Subsystem.LIDAR]),
            FailureEvent(failure_id="f2", failure_type="localization_loss",
                         severity=Severity.CRITICAL, root_cause="Loc loss",
                         timestamp=2.0, subsystems_affected=[Subsystem.LOCALIZATION]),
        ]
        roots = self.analyzer.analyze(failures)
        assert len(roots) == 1
        assert "cascading" in roots[0].description

    def test_independent_failures(self):
        failures = [
            FailureEvent(failure_id="f1", failure_type="sensor_failure",
                         severity=Severity.HIGH, root_cause="IMU spike",
                         timestamp=1.0, subsystems_affected=[Subsystem.IMU]),
            FailureEvent(failure_id="f2", failure_type="planning_failure",
                         severity=Severity.HIGH, root_cause="No path",
                         timestamp=20.0, subsystems_affected=[Subsystem.PLANNING]),
        ]
        roots = self.analyzer.analyze(failures)
        assert len(roots) == 2

    def test_empty(self):
        roots = self.analyzer.analyze([])
        assert roots == []

    def test_recommendations(self):
        failures = [
            FailureEvent(failure_id="f1", failure_type="sensor_failure",
                         severity=Severity.HIGH, root_cause="LiDAR fail",
                         timestamp=1.0, subsystems_affected=[Subsystem.LIDAR]),
        ]
        roots = self.analyzer.analyze(failures)
        assert len(roots[0].recommended_actions) > 0

    def test_causal_graph(self):
        assert Subsystem.LOCALIZATION in CAUSAL_GRAPH[Subsystem.LIDAR]
        assert Subsystem.CONTROL in CAUSAL_GRAPH[Subsystem.LOCALIZATION]

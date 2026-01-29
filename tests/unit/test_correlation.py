"""Tests for anomaly correlation."""
import pytest
from rla.core.types import Anomaly, Severity, Subsystem
from rla.core.config import AnalyzerConfig
from rla.detectors.correlation import AnomalyCorrelator


class TestCorrelation:
    def setup_method(self):
        self.config = AnalyzerConfig(correlation_window=2.0)
        self.correlator = AnomalyCorrelator(self.config)

    def test_correlate_close_events(self):
        anomalies = [
            Anomaly(anomaly_type="spike", severity=Severity.HIGH, timestamp=1.0,
                    subsystem=Subsystem.IMU, description="imu spike"),
            Anomaly(anomaly_type="loss", severity=Severity.HIGH, timestamp=1.5,
                    subsystem=Subsystem.LOCALIZATION, description="loc loss"),
        ]
        groups = self.correlator.correlate(anomalies)
        assert len(groups) == 1
        assert len(groups[0]) == 2

    def test_no_correlate_far_events(self):
        anomalies = [
            Anomaly(anomaly_type="spike", severity=Severity.HIGH, timestamp=1.0,
                    subsystem=Subsystem.IMU, description="imu spike"),
            Anomaly(anomaly_type="loss", severity=Severity.HIGH, timestamp=10.0,
                    subsystem=Subsystem.LOCALIZATION, description="loc loss"),
        ]
        groups = self.correlator.correlate(anomalies)
        assert len(groups) == 0

    def test_no_correlate_same_subsystem(self):
        anomalies = [
            Anomaly(anomaly_type="spike1", severity=Severity.HIGH, timestamp=1.0,
                    subsystem=Subsystem.IMU, description="spike 1"),
            Anomaly(anomaly_type="spike2", severity=Severity.HIGH, timestamp=1.5,
                    subsystem=Subsystem.IMU, description="spike 2"),
        ]
        groups = self.correlator.correlate(anomalies)
        assert len(groups) == 0

    def test_subsystem_health(self):
        anomalies = [
            Anomaly(anomaly_type="spike", severity=Severity.CRITICAL, timestamp=1.0,
                    subsystem=Subsystem.IMU, description="spike"),
            Anomaly(anomaly_type="spike", severity=Severity.CRITICAL, timestamp=2.0,
                    subsystem=Subsystem.IMU, description="spike"),
        ]
        health = self.correlator.compute_subsystem_health(anomalies)
        assert health["imu"] == "critical"

    def test_empty_anomalies(self):
        groups = self.correlator.correlate([])
        assert groups == []

    def test_cascade_chain(self):
        anomalies = [
            Anomaly(anomaly_type="dropout", severity=Severity.HIGH, timestamp=1.0,
                    subsystem=Subsystem.LIDAR, description="dropout"),
            Anomaly(anomaly_type="loss", severity=Severity.HIGH, timestamp=2.0,
                    subsystem=Subsystem.LOCALIZATION, description="loss"),
            Anomaly(anomaly_type="alert", severity=Severity.CRITICAL, timestamp=3.0,
                    subsystem=Subsystem.SAFETY, description="alert"),
        ]
        chains = self.correlator.find_cascade_chains(anomalies)
        assert len(chains) >= 1

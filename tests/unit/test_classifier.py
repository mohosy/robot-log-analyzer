"""Tests for failure classifier."""
import pytest
from rla.core.types import Anomaly, Severity, Subsystem
from rla.classifiers.failure_classifier import FailureClassifier, FailureCategory


class TestFailureClassifier:
    def setup_method(self):
        self.classifier = FailureClassifier()

    def test_classify_lidar_failure(self):
        anomalies = [
            Anomaly(anomaly_type="lidar_dropout", severity=Severity.CRITICAL, timestamp=1.0,
                    subsystem=Subsystem.LIDAR, description="LiDAR dropout detected"),
            Anomaly(anomaly_type="lidar_dropout", severity=Severity.CRITICAL, timestamp=2.0,
                    subsystem=Subsystem.LIDAR, description="LiDAR dropout detected"),
            Anomaly(anomaly_type="sensor_stale", severity=Severity.CRITICAL, timestamp=3.0,
                    subsystem=Subsystem.LIDAR, description="LiDAR stale data"),
        ]
        failures = self.classifier.classify(anomalies)
        assert len(failures) >= 1
        assert any(f.failure_type == "sensor_failure" for f in failures)

    def test_classify_imu_degradation(self):
        anomalies = [
            Anomaly(anomaly_type="imu_spike", severity=Severity.HIGH, timestamp=1.0,
                    subsystem=Subsystem.IMU, description="IMU spike detected"),
            Anomaly(anomaly_type="imu_drift", severity=Severity.HIGH, timestamp=2.0,
                    subsystem=Subsystem.IMU, description="IMU drift detected"),
        ]
        failures = self.classifier.classify(anomalies)
        assert len(failures) >= 1
        assert any(f.failure_type == "sensor_degradation" for f in failures)

    def test_classify_collision(self):
        anomalies = [
            Anomaly(anomaly_type="proximity", severity=Severity.CRITICAL, timestamp=1.0,
                    subsystem=Subsystem.SAFETY, description="collision proximity alert"),
        ]
        failures = self.classifier.classify(anomalies)
        assert len(failures) >= 1
        assert any(f.failure_type == "collision" for f in failures)

    def test_classify_empty(self):
        failures = self.classifier.classify([])
        assert len(failures) == 0

    def test_unmatched_high_severity(self):
        anomalies = [
            Anomaly(anomaly_type="weird", severity=Severity.CRITICAL, timestamp=1.0,
                    subsystem=Subsystem.POWER, description="something weird"),
        ]
        failures = self.classifier.classify(anomalies)
        assert len(failures) >= 1
        assert any(f.failure_type == "unknown" for f in failures)

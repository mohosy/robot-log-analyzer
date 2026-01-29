"""Tests for sensor anomaly detection."""
import pytest
from rla.core.types import LogEntry, LogLevel, Subsystem, Severity
from rla.core.config import AnalyzerConfig
from rla.detectors.sensor_detector import SensorAnomalyDetector


class TestSensorDetector:
    def setup_method(self):
        self.config = AnalyzerConfig()
        self.detector = SensorAnomalyDetector(self.config)

    def test_imu_accel_spike(self):
        entries = [
            LogEntry(timestamp=1.0, level=LogLevel.DEBUG, subsystem=Subsystem.IMU,
                     message="reading", fields={"accel_magnitude": 100.0}),
        ]
        anomalies = self.detector.detect(entries)
        assert len(anomalies) == 1
        assert anomalies[0].anomaly_type == "imu_accel_spike"

    def test_imu_no_spike(self):
        entries = [
            LogEntry(timestamp=1.0, level=LogLevel.DEBUG, subsystem=Subsystem.IMU,
                     message="reading", fields={"accel_magnitude": 10.0}),
        ]
        anomalies = self.detector.detect(entries)
        spike_anomalies = [a for a in anomalies if a.anomaly_type == "imu_accel_spike"]
        assert len(spike_anomalies) == 0

    def test_lidar_dropout(self):
        entries = [
            LogEntry(timestamp=1.0, level=LogLevel.DEBUG, subsystem=Subsystem.LIDAR,
                     message="scan", fields={"dropout_ratio": 0.8}),
        ]
        anomalies = self.detector.detect(entries)
        dropout = [a for a in anomalies if a.anomaly_type == "lidar_dropout"]
        assert len(dropout) == 1

    def test_odom_velocity_spike(self):
        entries = [
            LogEntry(timestamp=1.0, level=LogLevel.DEBUG, subsystem=Subsystem.ODOMETRY,
                     message="update", fields={"velocity": 20.0}),
        ]
        anomalies = self.detector.detect(entries)
        spikes = [a for a in anomalies if a.anomaly_type == "odom_velocity_spike"]
        assert len(spikes) == 1

    def test_sensor_staleness(self):
        entries = [
            LogEntry(timestamp=1.0, level=LogLevel.DEBUG, subsystem=Subsystem.IMU, message="a"),
            LogEntry(timestamp=20.0, level=LogLevel.DEBUG, subsystem=Subsystem.IMU, message="b"),
        ]
        anomalies = self.detector.detect(entries)
        stale = [a for a in anomalies if a.anomaly_type == "sensor_stale"]
        assert len(stale) == 1

    def test_no_anomalies_normal(self):
        entries = [
            LogEntry(timestamp=float(i), level=LogLevel.DEBUG, subsystem=Subsystem.IMU,
                     message="reading", fields={"accel_magnitude": 10.0})
            for i in range(10)
        ]
        anomalies = self.detector.detect(entries)
        spikes = [a for a in anomalies if "spike" in a.anomaly_type]
        assert len(spikes) == 0

"""Detect sensor anomalies: spikes, dropouts, drift, staleness."""

from typing import List
from rla.core.types import LogEntry, Anomaly, Severity, Subsystem
from rla.core.config import AnalyzerConfig


class SensorAnomalyDetector:
    """Detect anomalies in sensor log data."""

    def __init__(self, config: AnalyzerConfig = None):
        self.config = config or AnalyzerConfig()

    def detect(self, entries: List[LogEntry]) -> List[Anomaly]:
        anomalies = []
        anomalies.extend(self._detect_imu_spikes(entries))
        anomalies.extend(self._detect_lidar_dropout(entries))
        anomalies.extend(self._detect_odom_spikes(entries))
        anomalies.extend(self._detect_sensor_staleness(entries))
        return anomalies

    def _detect_imu_spikes(self, entries: List[LogEntry]) -> List[Anomaly]:
        anomalies = []
        imu_entries = [e for e in entries if e.subsystem == Subsystem.IMU]
        for e in imu_entries:
            accel = e.get_field("accel_magnitude", e.get_field("accel", 0))
            gyro = e.get_field("gyro_magnitude", e.get_field("gyro", 0))
            if isinstance(accel, (int, float)) and accel > self.config.imu_accel_spike:
                anomalies.append(Anomaly(
                    anomaly_type="imu_accel_spike",
                    severity=Severity.HIGH,
                    timestamp=e.timestamp,
                    subsystem=Subsystem.IMU,
                    description=f"IMU acceleration spike: {accel:.1f} m/s^2",
                    evidence=[e],
                    context={"value": accel, "threshold": self.config.imu_accel_spike},
                ))
            if isinstance(gyro, (int, float)) and gyro > self.config.imu_gyro_spike:
                anomalies.append(Anomaly(
                    anomaly_type="imu_gyro_spike",
                    severity=Severity.HIGH,
                    timestamp=e.timestamp,
                    subsystem=Subsystem.IMU,
                    description=f"IMU gyro spike: {gyro:.1f} rad/s",
                    evidence=[e],
                    context={"value": gyro, "threshold": self.config.imu_gyro_spike},
                ))
        return anomalies

    def _detect_lidar_dropout(self, entries: List[LogEntry]) -> List[Anomaly]:
        anomalies = []
        lidar_entries = [e for e in entries if e.subsystem == Subsystem.LIDAR]
        for e in lidar_entries:
            dropout_ratio = e.get_field("dropout_ratio", e.get_field("dropout", 0))
            if isinstance(dropout_ratio, (int, float)) and dropout_ratio > self.config.lidar_dropout_threshold:
                anomalies.append(Anomaly(
                    anomaly_type="lidar_dropout",
                    severity=Severity.HIGH,
                    timestamp=e.timestamp,
                    subsystem=Subsystem.LIDAR,
                    description=f"LiDAR dropout: {dropout_ratio:.0%} invalid readings",
                    evidence=[e],
                    context={"ratio": dropout_ratio},
                ))
        return anomalies

    def _detect_odom_spikes(self, entries: List[LogEntry]) -> List[Anomaly]:
        anomalies = []
        odom_entries = [e for e in entries if e.subsystem == Subsystem.ODOMETRY]
        for e in odom_entries:
            vel = e.get_field("velocity", e.get_field("speed", 0))
            if isinstance(vel, (int, float)) and vel > self.config.odom_velocity_spike:
                anomalies.append(Anomaly(
                    anomaly_type="odom_velocity_spike",
                    severity=Severity.MEDIUM,
                    timestamp=e.timestamp,
                    subsystem=Subsystem.ODOMETRY,
                    description=f"Odometry velocity spike: {vel:.2f} m/s",
                    evidence=[e],
                    context={"value": vel},
                ))
        return anomalies

    def _detect_sensor_staleness(self, entries: List[LogEntry]) -> List[Anomaly]:
        """Detect gaps in sensor data streams."""
        anomalies = []
        sensor_subs = [Subsystem.IMU, Subsystem.LIDAR, Subsystem.ODOMETRY]
        for sub in sensor_subs:
            sub_entries = [e for e in entries if e.subsystem == sub]
            if len(sub_entries) < 2:
                continue
            for i in range(1, len(sub_entries)):
                gap = sub_entries[i].timestamp - sub_entries[i-1].timestamp
                if gap > self.config.max_message_gap:
                    anomalies.append(Anomaly(
                        anomaly_type="sensor_stale",
                        severity=Severity.HIGH,
                        timestamp=sub_entries[i].timestamp,
                        subsystem=sub,
                        description=f"{sub.value} data gap: {gap:.1f}s",
                        evidence=[sub_entries[i-1], sub_entries[i]],
                        context={"gap_seconds": gap},
                    ))
        return anomalies

"""Detect safety-related anomalies: collisions, tilts, localization loss."""

from typing import List
from rla.core.types import LogEntry, Anomaly, Severity, Subsystem
from rla.core.config import AnalyzerConfig


class SafetyAnomalyDetector:
    """Detect safety-critical anomalies."""

    def __init__(self, config: AnalyzerConfig = None):
        self.config = config or AnalyzerConfig()

    def detect(self, entries: List[LogEntry]) -> List[Anomaly]:
        anomalies = []
        anomalies.extend(self._detect_collision_proximity(entries))
        anomalies.extend(self._detect_body_tilt(entries))
        anomalies.extend(self._detect_localization_loss(entries))
        anomalies.extend(self._detect_error_bursts(entries))
        return anomalies

    def _detect_collision_proximity(self, entries: List[LogEntry]) -> List[Anomaly]:
        anomalies = []
        for e in entries:
            min_dist = e.get_field("min_obstacle_dist", e.get_field("min_dist"))
            if isinstance(min_dist, (int, float)) and min_dist < self.config.collision_distance:
                sev = Severity.CRITICAL if min_dist < 0.1 else Severity.HIGH
                anomalies.append(Anomaly(
                    anomaly_type="collision_proximity",
                    severity=sev,
                    timestamp=e.timestamp,
                    subsystem=e.subsystem,
                    description=f"Obstacle at {min_dist:.2f}m (threshold: {self.config.collision_distance}m)",
                    evidence=[e],
                    context={"distance": min_dist},
                ))
        return anomalies

    def _detect_body_tilt(self, entries: List[LogEntry]) -> List[Anomaly]:
        anomalies = []
        for e in entries:
            roll = e.get_field("roll", 0)
            pitch = e.get_field("pitch", 0)
            if not isinstance(roll, (int, float)):
                roll = 0
            if not isinstance(pitch, (int, float)):
                pitch = 0
            max_tilt = max(abs(roll), abs(pitch))
            if max_tilt > self.config.max_body_tilt:
                anomalies.append(Anomaly(
                    anomaly_type="excessive_tilt",
                    severity=Severity.CRITICAL,
                    timestamp=e.timestamp,
                    subsystem=e.subsystem,
                    description=f"Body tilt {max_tilt:.2f} rad > {self.config.max_body_tilt} rad",
                    evidence=[e],
                    context={"roll": roll, "pitch": pitch},
                ))
        return anomalies

    def _detect_localization_loss(self, entries: List[LogEntry]) -> List[Anomaly]:
        anomalies = []
        loc_entries = [e for e in entries if e.subsystem == Subsystem.LOCALIZATION]
        for e in loc_entries:
            unc = e.get_field("uncertainty", e.get_field("covariance"))
            if isinstance(unc, (int, float)) and unc > self.config.localization_uncertainty_max:
                anomalies.append(Anomaly(
                    anomaly_type="localization_loss",
                    severity=Severity.HIGH,
                    timestamp=e.timestamp,
                    subsystem=Subsystem.LOCALIZATION,
                    description=f"Localization uncertainty {unc:.2f} > {self.config.localization_uncertainty_max}",
                    evidence=[e],
                    context={"uncertainty": unc},
                ))
        return anomalies

    def _detect_error_bursts(self, entries: List[LogEntry]) -> List[Anomaly]:
        """Detect bursts of ERROR/FATAL messages."""
        anomalies = []
        from rla.core.types import LogLevel
        errors = [e for e in entries if e.level in (LogLevel.ERROR, LogLevel.FATAL)]
        if len(errors) < 3:
            return anomalies

        # Sliding window: >5 errors in 2 seconds
        for i in range(len(errors)):
            window_end = errors[i].timestamp + 2.0
            burst = [e for e in errors[i:] if e.timestamp <= window_end]
            if len(burst) >= 5:
                anomalies.append(Anomaly(
                    anomaly_type="error_burst",
                    severity=Severity.CRITICAL,
                    timestamp=errors[i].timestamp,
                    subsystem=Subsystem.UNKNOWN,
                    description=f"Error burst: {len(burst)} errors in 2s",
                    evidence=burst[:5],
                    context={"count": len(burst)},
                ))
                break  # One report
        return anomalies

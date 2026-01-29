"""Detect timing anomalies: jitter, rate violations, message gaps."""

import numpy as np
from typing import List, Dict
from collections import defaultdict
from rla.core.types import LogEntry, Anomaly, Severity, Subsystem
from rla.core.config import AnalyzerConfig


class TimingAnomalyDetector:
    """Detect timing-related anomalies in log streams."""

    def __init__(self, config: AnalyzerConfig = None):
        self.config = config or AnalyzerConfig()

    def detect(self, entries: List[LogEntry]) -> List[Anomaly]:
        anomalies = []
        anomalies.extend(self._detect_rate_violations(entries))
        anomalies.extend(self._detect_jitter(entries))
        anomalies.extend(self._detect_out_of_order(entries))
        return anomalies

    def _detect_rate_violations(self, entries: List[LogEntry]) -> List[Anomaly]:
        """Detect subsystems publishing below minimum rate."""
        anomalies = []
        sensor_subs = [Subsystem.IMU, Subsystem.LIDAR, Subsystem.ODOMETRY]

        for sub in sensor_subs:
            sub_entries = [e for e in entries if e.subsystem == sub]
            if len(sub_entries) < 10:
                continue

            # Compute rate over sliding windows
            window = 2.0
            t_start = sub_entries[0].timestamp
            t_end = sub_entries[-1].timestamp
            t = t_start
            while t + window <= t_end:
                count = sum(1 for e in sub_entries
                            if t <= e.timestamp < t + window)
                rate = count / window
                if rate < self.config.min_sensor_rate:
                    anomalies.append(Anomaly(
                        anomaly_type="low_rate",
                        severity=Severity.MEDIUM,
                        timestamp=t,
                        subsystem=sub,
                        description=f"{sub.value} rate {rate:.1f} Hz < {self.config.min_sensor_rate} Hz",
                        context={"rate": rate, "window": window},
                    ))
                    t += window  # Skip ahead
                else:
                    t += window
        return anomalies

    def _detect_jitter(self, entries: List[LogEntry]) -> List[Anomaly]:
        """Detect excessive timing jitter in periodic subsystems."""
        anomalies = []
        sensor_subs = [Subsystem.IMU, Subsystem.LIDAR, Subsystem.ODOMETRY]

        for sub in sensor_subs:
            sub_entries = [e for e in entries if e.subsystem == sub]
            if len(sub_entries) < 10:
                continue

            dts = [sub_entries[i].timestamp - sub_entries[i-1].timestamp
                   for i in range(1, len(sub_entries))]
            mean_dt = np.mean(dts)
            std_dt = np.std(dts)

            if mean_dt > 0 and std_dt / mean_dt > self.config.timing_jitter_threshold:
                anomalies.append(Anomaly(
                    anomaly_type="timing_jitter",
                    severity=Severity.MEDIUM,
                    timestamp=sub_entries[0].timestamp,
                    subsystem=sub,
                    description=f"{sub.value} timing jitter: CV={std_dt/mean_dt:.2f}",
                    context={"mean_dt": mean_dt, "std_dt": std_dt,
                             "cv": std_dt / mean_dt},
                ))
        return anomalies

    def _detect_out_of_order(self, entries: List[LogEntry]) -> List[Anomaly]:
        """Detect out-of-order timestamps."""
        anomalies = []
        for i in range(1, len(entries)):
            if entries[i].timestamp < entries[i-1].timestamp:
                anomalies.append(Anomaly(
                    anomaly_type="out_of_order",
                    severity=Severity.LOW,
                    timestamp=entries[i].timestamp,
                    subsystem=entries[i].subsystem,
                    description=f"Out-of-order timestamp at line {entries[i].line_number}",
                    evidence=[entries[i-1], entries[i]],
                ))
        return anomalies

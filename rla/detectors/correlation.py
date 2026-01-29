"""Correlate anomalies across subsystems to find root causes."""

from typing import List, Dict
from collections import defaultdict
from rla.core.types import Anomaly, Severity, Subsystem
from rla.core.config import AnalyzerConfig


class AnomalyCorrelator:
    """Find temporal correlations between anomalies from different subsystems."""

    def __init__(self, config: AnalyzerConfig = None):
        self.config = config or AnalyzerConfig()

    def correlate(self, anomalies: List[Anomaly]) -> List[List[Anomaly]]:
        """Group anomalies that occur within the correlation window.

        Returns list of correlated groups (each a list of anomalies).
        """
        if not anomalies:
            return []

        sorted_anom = sorted(anomalies, key=lambda a: a.timestamp)
        groups = []
        used = set()

        for i, anchor in enumerate(sorted_anom):
            if i in used:
                continue
            group = [anchor]
            used.add(i)

            for j in range(i + 1, len(sorted_anom)):
                if j in used:
                    continue
                if sorted_anom[j].timestamp - anchor.timestamp > self.config.correlation_window:
                    break
                if sorted_anom[j].subsystem != anchor.subsystem:
                    group.append(sorted_anom[j])
                    used.add(j)

            if len(group) > 1:
                groups.append(group)

        return groups

    def find_cascade_chains(self, anomalies: List[Anomaly]) -> List[List[Anomaly]]:
        """Find causal chains: sensor failure -> localization loss -> safety issue."""
        chains = []
        sorted_anom = sorted(anomalies, key=lambda a: a.timestamp)

        # Known cascade patterns
        patterns = [
            [Subsystem.LIDAR, Subsystem.LOCALIZATION, Subsystem.SAFETY],
            [Subsystem.IMU, Subsystem.LOCALIZATION, Subsystem.CONTROL],
            [Subsystem.ODOMETRY, Subsystem.LOCALIZATION, Subsystem.NAVIGATION],
            [Subsystem.LIDAR, Subsystem.PERCEPTION, Subsystem.PLANNING],
        ]

        for pattern in patterns:
            chain = self._match_pattern(sorted_anom, pattern)
            if chain:
                chains.append(chain)

        return chains

    def _match_pattern(self, sorted_anom: List[Anomaly],
                       pattern: List[Subsystem]) -> List[Anomaly]:
        """Try to match a subsystem cascade pattern in the anomalies."""
        chain = []
        last_time = -1.0

        for target_sub in pattern:
            best = None
            for a in sorted_anom:
                if a.subsystem == target_sub and a.timestamp > last_time:
                    if best is None or a.timestamp < best.timestamp:
                        best = a
            if best is None:
                return []
            if chain and best.timestamp - chain[-1].timestamp > self.config.correlation_window * 2:
                return []
            chain.append(best)
            last_time = best.timestamp

        return chain

    def compute_subsystem_health(self, anomalies: List[Anomaly]) -> Dict[str, str]:
        """Rate each subsystem's health based on anomaly count and severity."""
        severity_scores = {
            Severity.LOW: 1,
            Severity.MEDIUM: 3,
            Severity.HIGH: 7,
            Severity.CRITICAL: 15,
        }

        scores = defaultdict(int)
        for a in anomalies:
            scores[a.subsystem.value] += severity_scores.get(a.severity, 1)

        health = {}
        for sub, score in scores.items():
            if score == 0:
                health[sub] = "healthy"
            elif score < 5:
                health[sub] = "degraded"
            elif score < 20:
                health[sub] = "warning"
            else:
                health[sub] = "critical"

        return health

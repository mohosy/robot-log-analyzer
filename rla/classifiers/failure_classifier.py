"""Failure classification from anomaly patterns."""

from dataclasses import dataclass, field
from typing import List, Dict, Optional
from enum import Enum
from rla.core.types import Anomaly, FailureEvent, Severity, Subsystem


class FailureCategory(Enum):
    SENSOR_DEGRADATION = "sensor_degradation"
    SENSOR_FAILURE = "sensor_failure"
    LOCALIZATION_DRIFT = "localization_drift"
    LOCALIZATION_LOSS = "localization_loss"
    PLANNING_FAILURE = "planning_failure"
    CONTROL_INSTABILITY = "control_instability"
    COLLISION = "collision"
    COMMUNICATION_LOSS = "communication_loss"
    SOFTWARE_ERROR = "software_error"
    UNKNOWN = "unknown"


@dataclass
class ClassificationRule:
    category: FailureCategory
    required_subsystems: List[Subsystem]
    required_keywords: List[str]
    min_anomalies: int = 1
    severity_threshold: Severity = Severity.HIGH
    description: str = ""


class FailureClassifier:
    """Classify anomaly clusters into failure categories."""

    def __init__(self):
        self.rules = self._default_rules()

    def _default_rules(self) -> List[ClassificationRule]:
        return [
            ClassificationRule(
                category=FailureCategory.SENSOR_FAILURE,
                required_subsystems=[Subsystem.LIDAR],
                required_keywords=["dropout", "stale"],
                min_anomalies=3,
                severity_threshold=Severity.CRITICAL,
                description="Multiple LiDAR dropouts indicating hardware failure",
            ),
            ClassificationRule(
                category=FailureCategory.SENSOR_DEGRADATION,
                required_subsystems=[Subsystem.IMU],
                required_keywords=["spike", "drift"],
                min_anomalies=2,
                severity_threshold=Severity.HIGH,
                description="IMU showing noise spikes or drift",
            ),
            ClassificationRule(
                category=FailureCategory.LOCALIZATION_LOSS,
                required_subsystems=[Subsystem.LOCALIZATION],
                required_keywords=["uncertainty", "loss", "diverge"],
                min_anomalies=2,
                severity_threshold=Severity.CRITICAL,
                description="Localization confidence lost",
            ),
            ClassificationRule(
                category=FailureCategory.LOCALIZATION_DRIFT,
                required_subsystems=[Subsystem.LOCALIZATION],
                required_keywords=["drift", "error"],
                min_anomalies=1,
                severity_threshold=Severity.HIGH,
                description="Localization drifting from ground truth",
            ),
            ClassificationRule(
                category=FailureCategory.PLANNING_FAILURE,
                required_subsystems=[Subsystem.PLANNING],
                required_keywords=["fail", "timeout", "no_path"],
                min_anomalies=1,
                severity_threshold=Severity.CRITICAL,
                description="Path planning failed to find solution",
            ),
            ClassificationRule(
                category=FailureCategory.CONTROL_INSTABILITY,
                required_subsystems=[Subsystem.CONTROL],
                required_keywords=["oscillat", "unstable", "overshoot"],
                min_anomalies=2,
                severity_threshold=Severity.HIGH,
                description="Control loop showing instability",
            ),
            ClassificationRule(
                category=FailureCategory.COLLISION,
                required_subsystems=[Subsystem.SAFETY],
                required_keywords=["collision", "impact", "proximity"],
                min_anomalies=1,
                severity_threshold=Severity.CRITICAL,
                description="Collision detected or imminent",
            ),
            ClassificationRule(
                category=FailureCategory.SOFTWARE_ERROR,
                required_subsystems=[],
                required_keywords=["exception", "error", "crash", "segfault"],
                min_anomalies=1,
                severity_threshold=Severity.CRITICAL,
                description="Software error or crash",
            ),
        ]

    def classify(self, anomalies: List[Anomaly]) -> List[FailureEvent]:
        """Classify a list of anomalies into failure events."""
        failures = []
        matched_indices = set()

        for rule in self.rules:
            matching = []
            for i, a in enumerate(anomalies):
                if i in matched_indices:
                    continue
                if rule.required_subsystems and a.subsystem not in rule.required_subsystems:
                    continue
                if a.severity not in self._get_equal_or_higher_severity(rule.severity_threshold):
                    continue
                text = a.description.lower()
                if rule.required_keywords and not any(k in text for k in rule.required_keywords):
                    continue
                matching.append((i, a))

            if len(matching) >= rule.min_anomalies:
                idxs = [m[0] for m in matching]
                matched_indices.update(idxs)
                anoms = [m[1] for m in matching]
                times = [a.timestamp for a in anoms]
                
                failure = FailureEvent(
                    failure_id=f"fail_{min(times):.2f}",
                    failure_type=rule.category.value,
                    severity=max(anoms, key=lambda a: self._severity_rank(a.severity)).severity,
                    root_cause=rule.description,
                    timestamp=min(times),
                    subsystems_affected=[rule.required_subsystems[0]] if rule.required_subsystems else [Subsystem.UNKNOWN],
                    anomalies=anoms,
                    recommendations=[],
                    context={},
                )
                failures.append(failure)

        # Unmatched anomalies with high severity become unknown failures
        for i, a in enumerate(anomalies):
            if i not in matched_indices and a.severity in [Severity.CRITICAL, Severity.HIGH]:
                failure = FailureEvent(
                    failure_id=f"fail_{a.timestamp:.2f}",
                    failure_type=FailureCategory.UNKNOWN.value,
                    severity=a.severity,
                    root_cause=f"Unclassified: {a.description}",
                    timestamp=a.timestamp,
                    subsystems_affected=[a.subsystem],
                    anomalies=[a],
                    recommendations=[],
                    context={},
                )
                failures.append(failure)

        failures.sort(key=lambda f: f.timestamp)
        return failures

    def _get_equal_or_higher_severity(self, threshold: Severity) -> List[Severity]:
        """Get all severity levels equal to or higher than threshold."""
        severity_order = [Severity.LOW, Severity.MEDIUM, Severity.HIGH, Severity.CRITICAL]
        idx = severity_order.index(threshold)
        return severity_order[idx:]

    def _severity_rank(self, severity: Severity) -> int:
        """Get rank of severity (higher is more severe)."""
        ranks = {
            Severity.LOW: 1,
            Severity.MEDIUM: 2,
            Severity.HIGH: 3,
            Severity.CRITICAL: 4,
        }
        return ranks.get(severity, 0)

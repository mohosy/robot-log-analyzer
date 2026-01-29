"""Root cause analysis from failure events and anomaly timelines."""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
from rla.core.types import Anomaly, FailureEvent, Subsystem, Severity


@dataclass
class RootCause:
    description: str
    confidence: float  # 0-1
    evidence: List[str] = field(default_factory=list)
    contributing_failures: List[FailureEvent] = field(default_factory=list)
    recommended_actions: List[str] = field(default_factory=list)


# Causal links: if subsystem A fails, it can cause failures in subsystem B
CAUSAL_GRAPH: Dict[Subsystem, List[Subsystem]] = {
    Subsystem.IMU: [Subsystem.LOCALIZATION, Subsystem.CONTROL],
    Subsystem.LIDAR: [Subsystem.LOCALIZATION, Subsystem.PLANNING, Subsystem.SAFETY],
    Subsystem.ODOMETRY: [Subsystem.LOCALIZATION],
    Subsystem.LOCALIZATION: [Subsystem.PLANNING, Subsystem.CONTROL, Subsystem.SAFETY],
    Subsystem.PLANNING: [Subsystem.CONTROL],
    Subsystem.CONTROL: [Subsystem.SAFETY],
}


class RootCauseAnalyzer:
    """Trace failure chains back to root causes using causal graph."""

    def __init__(self, time_window: float = 5.0):
        self.time_window = time_window

    def analyze(self, failures: List[FailureEvent]) -> List[RootCause]:
        """Find root causes from a list of failure events."""
        if not failures:
            return []

        failures = sorted(failures, key=lambda f: f.timestamp)
        roots = []
        used = set()

        for i, f in enumerate(failures):
            if i in used:
                continue
            # Check if this failure could be caused by an earlier one
            is_caused = False
            for j in range(i):
                if j in used:
                    continue
                earlier = failures[j]
                if (f.timestamp - earlier.timestamp) > self.time_window:
                    continue
                if earlier.subsystems_affected and earlier.subsystems_affected[0] in CAUSAL_GRAPH:
                    if f.subsystems_affected and f.subsystems_affected[0] in CAUSAL_GRAPH[earlier.subsystems_affected[0]]:
                        is_caused = True
                        break

            if not is_caused:
                # This is a root cause - find its chain
                chain = [f]
                used.add(i)
                for k in range(i + 1, len(failures)):
                    if k in used:
                        continue
                    candidate = failures[k]
                    if (candidate.timestamp - f.timestamp) > self.time_window:
                        break
                    for cf in chain:
                        if cf.subsystems_affected and cf.subsystems_affected[0] in CAUSAL_GRAPH:
                            if candidate.subsystems_affected and candidate.subsystems_affected[0] in CAUSAL_GRAPH[cf.subsystems_affected[0]]:
                                chain.append(candidate)
                                used.add(k)
                                break

                root = self._build_root_cause(f, chain)
                roots.append(root)

        return roots

    def _build_root_cause(self, trigger: FailureEvent,
                          chain: List[FailureEvent]) -> RootCause:
        evidence = []
        trigger_subsystem = trigger.subsystems_affected[0].value if trigger.subsystems_affected else "unknown"
        evidence.append(f"Initial failure: {trigger.root_cause} "
                        f"at t={trigger.timestamp:.2f}s in {trigger_subsystem}")
        for f in chain[1:]:
            f_subsystem = f.subsystems_affected[0].value if f.subsystems_affected else "unknown"
            evidence.append(f"Cascaded to {f_subsystem}: {f.root_cause} "
                            f"at t={f.timestamp:.2f}s")

        actions = self._recommend_actions(trigger)
        downstream = [f.subsystems_affected[0].value if f.subsystems_affected else "unknown" for f in chain[1:]]
        desc = (f"{trigger_subsystem} failure"
                + (f" cascading to {', '.join(downstream)}" if downstream else ""))
        confidence = min(0.5 + 0.1 * len(chain), 0.95)

        return RootCause(
            description=desc,
            confidence=confidence,
            evidence=evidence,
            contributing_failures=chain,
            recommended_actions=actions,
        )

    def _recommend_actions(self, failure: FailureEvent) -> List[str]:
        subsystem = failure.subsystems_affected[0] if failure.subsystems_affected else Subsystem.UNKNOWN
        
        actions = {
            Subsystem.IMU: ["Check IMU calibration", "Verify IMU mounting", "Check for electromagnetic interference"],
            Subsystem.LIDAR: ["Clean LiDAR lens", "Check LiDAR power supply", "Verify LiDAR firmware"],
            Subsystem.ODOMETRY: ["Check wheel encoders", "Calibrate odometry", "Check for wheel slip"],
            Subsystem.LOCALIZATION: ["Reset localization filter", "Check sensor inputs", "Verify map quality"],
            Subsystem.PLANNING: ["Check map for invalid regions", "Verify goal reachability", "Increase planning timeout"],
            Subsystem.CONTROL: ["Check PID gains", "Verify actuator health", "Check for mechanical issues"],
            Subsystem.SAFETY: ["Emergency stop", "Check collision sensors", "Inspect robot for damage"],
        }
        return actions.get(subsystem, ["Investigate logs manually"])

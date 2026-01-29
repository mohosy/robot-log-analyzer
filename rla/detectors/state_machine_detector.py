"""Detect state machine anomalies: invalid transitions, stuck states, rapid cycling."""

from typing import List, Dict, Optional
from rla.core.types import LogEntry, Anomaly, Severity, Subsystem
from rla.core.config import AnalyzerConfig


class StateMachineDetector:
    """Detect anomalies in robot state machine logs."""

    def __init__(self, config: AnalyzerConfig = None):
        self.config = config or AnalyzerConfig()

    def detect(self, entries: List[LogEntry]) -> List[Anomaly]:
        anomalies = []
        sm_entries = [e for e in entries if e.subsystem == Subsystem.STATE_MACHINE]
        if not sm_entries:
            return anomalies

        transitions = self._extract_transitions(sm_entries)
        anomalies.extend(self._detect_forbidden_transitions(transitions, sm_entries))
        anomalies.extend(self._detect_stuck_states(transitions))
        anomalies.extend(self._detect_rapid_cycling(transitions))
        return anomalies

    def _extract_transitions(self, entries: List[LogEntry]) -> List[dict]:
        """Extract state transitions from log entries."""
        transitions = []
        for e in entries:
            from_state = e.get_field("from", e.get_field("from_state"))
            to_state = e.get_field("to", e.get_field("to_state"))
            state = e.get_field("state")

            if from_state and to_state:
                transitions.append({
                    "timestamp": e.timestamp,
                    "from": str(from_state),
                    "to": str(to_state),
                    "entry": e,
                })
            elif state:
                if transitions:
                    prev = transitions[-1]["to"]
                    transitions.append({
                        "timestamp": e.timestamp,
                        "from": prev,
                        "to": str(state),
                        "entry": e,
                    })
                else:
                    transitions.append({
                        "timestamp": e.timestamp,
                        "from": "",
                        "to": str(state),
                        "entry": e,
                    })
        return transitions

    def _detect_forbidden_transitions(self, transitions: list,
                                       entries: list) -> List[Anomaly]:
        anomalies = []
        for t in transitions:
            from_s = t["from"].upper()
            to_s = t["to"].upper()
            forbidden = self.config.forbidden_transitions.get(from_s, [])
            if to_s in [f.upper() for f in forbidden]:
                anomalies.append(Anomaly(
                    anomaly_type="forbidden_transition",
                    severity=Severity.CRITICAL,
                    timestamp=t["timestamp"],
                    subsystem=Subsystem.STATE_MACHINE,
                    description=f"Forbidden transition: {from_s} -> {to_s}",
                    evidence=[t["entry"]],
                    context={"from": from_s, "to": to_s},
                ))
        return anomalies

    def _detect_stuck_states(self, transitions: list) -> List[Anomaly]:
        """Detect states held for too long."""
        anomalies = []
        for i in range(1, len(transitions)):
            duration = transitions[i]["timestamp"] - transitions[i-1]["timestamp"]
            if duration > self.config.max_state_duration:
                anomalies.append(Anomaly(
                    anomaly_type="stuck_state",
                    severity=Severity.MEDIUM,
                    timestamp=transitions[i-1]["timestamp"],
                    subsystem=Subsystem.STATE_MACHINE,
                    description=f"Stuck in {transitions[i-1]['to']} for {duration:.1f}s",
                    evidence=[transitions[i-1]["entry"]],
                    context={"state": transitions[i-1]["to"], "duration": duration},
                ))
        return anomalies

    def _detect_rapid_cycling(self, transitions: list) -> List[Anomaly]:
        """Detect rapid state cycling (oscillation)."""
        anomalies = []
        if len(transitions) < 6:
            return anomalies

        window = 10  # Look at 10 transitions
        for i in range(window, len(transitions)):
            recent = transitions[i-window:i]
            time_span = recent[-1]["timestamp"] - recent[0]["timestamp"]
            if time_span < 2.0 and time_span > 0:
                rate = len(recent) / time_span
                if rate > 5.0:  # >5 transitions per second
                    states = [t["to"] for t in recent]
                    unique = len(set(states))
                    if unique <= 3:  # Cycling between few states
                        anomalies.append(Anomaly(
                            anomaly_type="rapid_cycling",
                            severity=Severity.HIGH,
                            timestamp=recent[0]["timestamp"],
                            subsystem=Subsystem.STATE_MACHINE,
                            description=f"Rapid state cycling: {rate:.1f} transitions/s between {unique} states",
                            evidence=[t["entry"] for t in recent[:3]],
                            context={"rate": rate, "states": list(set(states))},
                        ))
                        break  # One report per window
        return anomalies

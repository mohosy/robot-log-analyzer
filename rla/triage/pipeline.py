"""End-to-end triage pipeline."""

from typing import List, Optional, Dict
from rla.core.types import LogEntry, Anomaly, FailureEvent, TriageReport
from rla.core.log_store import LogStore
from rla.core.config import AnalyzerConfig
from rla.parsers.auto_parser import auto_parse_file
from rla.detectors.sensor_detector import SensorAnomalyDetector
from rla.detectors.timing_detector import TimingAnomalyDetector
from rla.detectors.state_machine_detector import StateMachineDetector
from rla.detectors.safety_detector import SafetyAnomalyDetector
from rla.detectors.correlation import AnomalyCorrelator
from rla.classifiers.failure_classifier import FailureClassifier
from rla.classifiers.root_cause import RootCauseAnalyzer
from rla.reporting.report_generator import ReportGenerator, format_text_report, format_markdown_report


class TriagePipeline:
    """Full analysis pipeline: parse -> detect -> classify -> report."""

    def __init__(self, config: Optional[AnalyzerConfig] = None):
        self.config = config or AnalyzerConfig()
        self.store = LogStore()
        self.sensor_detector = SensorAnomalyDetector(self.config)
        self.timing_detector = TimingAnomalyDetector(self.config)
        self.state_machine_detector = StateMachineDetector(self.config)
        self.safety_detector = SafetyAnomalyDetector(self.config)
        self.correlator = AnomalyCorrelator()
        self.classifier = FailureClassifier()
        self.root_cause_analyzer = RootCauseAnalyzer()
        self.report_generator = ReportGenerator()

    def analyze_file(self, filepath: str) -> TriageReport:
        """Analyze a log file end-to-end."""
        entries = auto_parse_file(filepath)
        return self.analyze_entries(entries)

    def analyze_entries(self, entries: List[LogEntry]) -> TriageReport:
        """Analyze pre-parsed log entries."""
        self.store = LogStore()
        for e in entries:
            self.store.add(e)

        # Detect anomalies
        anomalies = []
        anomalies.extend(self.sensor_detector.detect(entries))
        anomalies.extend(self.timing_detector.detect(entries))
        anomalies.extend(self.state_machine_detector.detect(entries))
        anomalies.extend(self.safety_detector.detect(entries))
        anomalies.sort(key=lambda a: a.timestamp)

        # Correlate
        correlated = self.correlator.correlate(anomalies)
        health = self.correlator.compute_subsystem_health(anomalies)

        # Classify
        failures = self.classifier.classify(anomalies)

        # Root cause
        root_causes = self.root_cause_analyzer.analyze(failures)

        # Duration
        duration = 0.0
        if entries:
            duration = entries[-1].timestamp - entries[0].timestamp

        # Report
        report = self.report_generator.generate(
            anomalies=anomalies,
            failures=failures,
            root_causes=root_causes,
            subsystem_health=health,
            duration=duration,
        )
        return report

    def analyze_and_format(self, filepath: str, fmt: str = "text") -> str:
        """Analyze and return formatted report string."""
        report = self.analyze_file(filepath)
        if fmt == "markdown":
            return format_markdown_report(report)
        return format_text_report(report)

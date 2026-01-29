"""Tests for report generation."""
import pytest
from rla.core.types import Anomaly, FailureEvent, TriageReport, Severity, Subsystem
from rla.classifiers.root_cause import RootCause
from rla.reporting.report_generator import ReportGenerator, format_text_report, format_markdown_report


class TestReportGenerator:
    def setup_method(self):
        self.gen = ReportGenerator()

    def test_generate_empty(self):
        report = self.gen.generate(anomalies=[], failures=[], root_causes=[])
        assert isinstance(report, TriageReport)
        assert "0 anomalies" in report.summary

    def test_generate_with_failures(self):
        anomalies = [
            Anomaly(anomaly_type="spike", severity=Severity.HIGH, timestamp=1.0,
                    subsystem=Subsystem.IMU, description="spike"),
        ]
        failures = [
            FailureEvent(failure_id="f1", failure_type="sensor_degradation",
                         severity=Severity.HIGH, root_cause="IMU issue",
                         timestamp=1.0, subsystems_affected=[Subsystem.IMU],
                         anomalies=anomalies),
        ]
        root_causes = [
            RootCause(description="IMU failure", confidence=0.8,
                      recommended_actions=["Check IMU"]),
        ]
        report = self.gen.generate(anomalies=anomalies, failures=failures,
                                    root_causes=root_causes, duration=60.0)
        assert len(report.anomalies) == 1
        assert len(report.failures) == 1

    def test_format_text(self):
        report = TriageReport(session_id="test", summary="Test summary",
                              anomalies=[], failures=[])
        text = format_text_report(report)
        assert "TRIAGE REPORT" in text
        assert "Test summary" in text

    def test_format_markdown(self):
        report = TriageReport(session_id="test", summary="Test summary",
                              anomalies=[], failures=[])
        md = format_markdown_report(report)
        assert "# Robot Log Triage Report" in md
        assert "Test summary" in md

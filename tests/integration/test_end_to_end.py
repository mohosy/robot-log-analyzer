"""End-to-end integration tests."""
import pytest
import json
import tempfile
import os
from rla.utils.log_generator import LogGenerator
from rla.parsers.auto_parser import auto_parse_text
from rla.detectors.sensor_detector import SensorAnomalyDetector
from rla.detectors.safety_detector import SafetyAnomalyDetector
from rla.classifiers.failure_classifier import FailureClassifier
from rla.classifiers.root_cause import RootCauseAnalyzer
from rla.reporting.report_generator import ReportGenerator, format_text_report


class TestEndToEnd:
    def test_full_pipeline_manual(self):
        gen = LogGenerator(seed=42)
        entries = gen.generate_sensor_failure_run(duration=60.0, failure_time=30.0)

        # Detect
        sensor_det = SensorAnomalyDetector()
        safety_det = SafetyAnomalyDetector()
        anomalies = sensor_det.detect(entries) + safety_det.detect(entries)

        # Classify
        classifier = FailureClassifier()
        failures = classifier.classify(anomalies)

        # Root cause
        rca = RootCauseAnalyzer()
        roots = rca.analyze(failures)

        # Report
        reporter = ReportGenerator()
        report = reporter.generate(anomalies=anomalies, failures=failures,
                                    root_causes=roots, duration=60.0)
        text = format_text_report(report)
        assert len(text) > 0

    def test_json_roundtrip(self):
        gen = LogGenerator(seed=42)
        entries = gen.generate_normal_run(duration=5.0)
        json_text = gen.entries_to_json(entries)
        parsed = auto_parse_text(json_text)
        assert len(parsed) == len(entries)

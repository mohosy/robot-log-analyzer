"""Integration tests for the triage pipeline."""
import pytest
import tempfile
import os
from rla.core.types import LogLevel
from rla.utils.log_generator import LogGenerator
from rla.triage.pipeline import TriagePipeline


class TestPipeline:
    def setup_method(self):
        self.gen = LogGenerator(seed=42)
        self.pipeline = TriagePipeline()

    def test_analyze_normal_run(self):
        entries = self.gen.generate_normal_run(duration=30.0)
        report = self.pipeline.analyze_entries(entries)
        assert report is not None
        assert "anomalies" in report.summary.lower() or "analysis" in report.summary.lower()

    def test_analyze_sensor_failure(self):
        entries = self.gen.generate_sensor_failure_run(duration=60.0, failure_time=30.0)
        report = self.pipeline.analyze_entries(entries)
        assert report is not None
        assert len(report.anomalies) > 0 or len(report.failures) > 0

    def test_analyze_collision(self):
        entries = self.gen.generate_collision_run(duration=60.0, collision_time=45.0)
        report = self.pipeline.analyze_entries(entries)
        assert report is not None

    def test_analyze_file(self):
        entries = self.gen.generate_normal_run(duration=10.0)
        text = self.gen.entries_to_text(entries)
        with tempfile.NamedTemporaryFile(mode='w', suffix='.log', delete=False) as f:
            f.write(text)
            f.flush()
            report = self.pipeline.analyze_file(f.name)
        os.unlink(f.name)
        assert report is not None

    def test_analyze_and_format_text(self):
        entries = self.gen.generate_sensor_failure_run(duration=60.0)
        text = self.gen.entries_to_text(entries)
        with tempfile.NamedTemporaryFile(mode='w', suffix='.log', delete=False) as f:
            f.write(text)
            f.flush()
            output = self.pipeline.analyze_and_format(f.name, fmt="text")
        os.unlink(f.name)
        assert "TRIAGE REPORT" in output

    def test_analyze_and_format_markdown(self):
        entries = self.gen.generate_normal_run(duration=10.0)
        text = self.gen.entries_to_text(entries)
        with tempfile.NamedTemporaryFile(mode='w', suffix='.log', delete=False) as f:
            f.write(text)
            f.flush()
            output = self.pipeline.analyze_and_format(f.name, fmt="markdown")
        os.unlink(f.name)
        assert "# Robot Log Triage Report" in output

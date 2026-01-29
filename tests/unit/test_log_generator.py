"""Tests for log generator."""
import pytest
import json
from rla.core.types import LogLevel, Subsystem
from rla.utils.log_generator import LogGenerator


class TestLogGenerator:
    def setup_method(self):
        self.gen = LogGenerator(seed=42)

    def test_normal_run(self):
        entries = self.gen.generate_normal_run(duration=10.0)
        assert len(entries) > 0
        assert all(e.timestamp >= 0 for e in entries)
        subs = {e.subsystem for e in entries}
        assert Subsystem.IMU in subs
        assert Subsystem.ODOMETRY in subs

    def test_sensor_failure_run(self):
        entries = self.gen.generate_sensor_failure_run(duration=60.0, failure_time=30.0)
        assert len(entries) > 0
        error_entries = [e for e in entries if e.level == LogLevel.ERROR]
        assert len(error_entries) > 0

    def test_collision_run(self):
        entries = self.gen.generate_collision_run(duration=60.0, collision_time=45.0)
        assert len(entries) > 0
        collision_entries = [e for e in entries if "collision" in e.message]
        assert len(collision_entries) > 0

    def test_entries_to_text(self):
        entries = self.gen.generate_normal_run(duration=2.0)
        text = self.gen.entries_to_text(entries)
        assert len(text) > 0
        lines = text.strip().split('\n')
        assert len(lines) == len(entries)

    def test_entries_to_json(self):
        entries = self.gen.generate_normal_run(duration=2.0)
        json_text = self.gen.entries_to_json(entries)
        lines = json_text.strip().split('\n')
        for line in lines:
            obj = json.loads(line)
            assert "timestamp" in obj
            assert "level" in obj

    def test_deterministic(self):
        gen1 = LogGenerator(seed=123)
        gen2 = LogGenerator(seed=123)
        e1 = gen1.generate_normal_run(duration=5.0)
        e2 = gen2.generate_normal_run(duration=5.0)
        assert len(e1) == len(e2)
        for a, b in zip(e1, e2):
            assert a.timestamp == b.timestamp

"""Tests for log parsers."""
import pytest
import json
import tempfile
import os
from rla.core.types import LogLevel, Subsystem
from rla.parsers.text_parser import parse_line, parse_text, parse_file
from rla.parsers.json_parser import parse_json_line, parse_json_text, parse_json_file
from rla.parsers.auto_parser import detect_format, auto_parse_text


class TestTextParser:
    def test_parse_line(self):
        line = "1.000 INFO [imu] sensor reading accel=9.81"
        entry = parse_line(line)
        assert entry is not None
        assert entry.timestamp == 1.0
        assert entry.level == LogLevel.INFO
        assert entry.subsystem == Subsystem.IMU
        assert entry.fields["accel"] == 9.81

    def test_parse_line_empty(self):
        assert parse_line("") is None
        assert parse_line("   ") is None

    def test_parse_line_invalid(self):
        assert parse_line("not a log line") is None

    def test_parse_text(self):
        text = "1.000 INFO [imu] reading\n2.000 WARN [lidar] dropout"
        entries = parse_text(text)
        assert len(entries) == 2
        assert entries[0].timestamp == 1.0
        assert entries[1].level == LogLevel.WARN

    def test_parse_file(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.log', delete=False) as f:
            f.write("1.000 INFO [imu] test\n2.000 ERROR [lidar] fail\n")
            f.flush()
            entries = parse_file(f.name)
        os.unlink(f.name)
        assert len(entries) == 2

    def test_field_extraction(self):
        line = "1.000 DEBUG [odom] update velocity=1.5 x=10.0 y=5.0"
        entry = parse_line(line)
        assert entry.fields["velocity"] == 1.5
        assert entry.fields["x"] == 10.0

    def test_subsystem_mapping(self):
        for sub, expected in [("imu", Subsystem.IMU), ("lidar", Subsystem.LIDAR),
                               ("odom", Subsystem.ODOMETRY), ("safety", Subsystem.SAFETY)]:
            entry = parse_line(f"1.0 INFO [{sub}] test")
            assert entry.subsystem == expected


class TestJsonParser:
    def test_parse_json_line(self):
        obj = {"timestamp": 1.0, "level": "INFO", "subsystem": "imu", "message": "test"}
        entry = parse_json_line(json.dumps(obj))
        assert entry is not None
        assert entry.timestamp == 1.0
        assert entry.subsystem == Subsystem.IMU

    def test_parse_json_with_fields(self):
        obj = {"timestamp": 1.0, "level": "DEBUG", "subsystem": "imu",
               "message": "reading", "fields": {"accel": 9.81}}
        entry = parse_json_line(json.dumps(obj))
        assert entry.fields["accel"] == 9.81

    def test_parse_json_text(self):
        lines = [
            json.dumps({"timestamp": 1.0, "level": "INFO", "subsystem": "imu", "message": "a"}),
            json.dumps({"timestamp": 2.0, "level": "ERROR", "subsystem": "lidar", "message": "b"}),
        ]
        entries = parse_json_text("\n".join(lines))
        assert len(entries) == 2

    def test_parse_json_file(self):
        obj = {"timestamp": 1.0, "level": "INFO", "subsystem": "imu", "message": "test"}
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            f.write(json.dumps(obj) + "\n")
            f.flush()
            entries = parse_json_file(f.name)
        os.unlink(f.name)
        assert len(entries) == 1


class TestAutoParser:
    def test_detect_json(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.log', delete=False) as f:
            f.write('{"timestamp": 1.0}\n')
            f.flush()
            fmt = detect_format(f.name)
        os.unlink(f.name)
        assert fmt == "json"

    def test_detect_text(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.log', delete=False) as f:
            f.write("1.0 INFO [imu] test\n")
            f.flush()
            fmt = detect_format(f.name)
        os.unlink(f.name)
        assert fmt == "text"

    def test_auto_parse_text(self):
        text = "1.000 INFO [imu] reading"
        entries = auto_parse_text(text)
        assert len(entries) == 1

    def test_auto_parse_json(self):
        text = json.dumps({"timestamp": 1.0, "level": "INFO", "subsystem": "imu", "message": "test"})
        entries = auto_parse_text(text)
        assert len(entries) == 1

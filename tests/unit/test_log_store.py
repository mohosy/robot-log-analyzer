"""Tests for log store."""
import pytest
from rla.core.types import LogEntry, LogLevel, Subsystem
from rla.core.log_store import LogStore


class TestLogStore:
    def setup_method(self):
        self.store = LogStore()

    def test_add_and_count(self):
        self.store.add(LogEntry(timestamp=1.0, level=LogLevel.INFO,
                                subsystem=Subsystem.IMU, message="test"))
        assert len(self.store) == 1

    def test_get_by_subsystem(self):
        self.store.add(LogEntry(timestamp=1.0, level=LogLevel.INFO,
                                subsystem=Subsystem.IMU, message="a"))
        self.store.add(LogEntry(timestamp=2.0, level=LogLevel.INFO,
                                subsystem=Subsystem.LIDAR, message="b"))
        imu = self.store.get_by_subsystem(Subsystem.IMU)
        assert len(imu) == 1

    def test_get_by_level(self):
        self.store.add(LogEntry(timestamp=1.0, level=LogLevel.ERROR,
                                subsystem=Subsystem.IMU, message="err"))
        self.store.add(LogEntry(timestamp=2.0, level=LogLevel.DEBUG,
                                subsystem=Subsystem.IMU, message="dbg"))
        errors = self.store.get_by_level(LogLevel.ERROR)
        assert len(errors) == 1

    def test_empty_store(self):
        assert len(self.store) == 0
        assert self.store.get_by_subsystem(Subsystem.IMU) == []

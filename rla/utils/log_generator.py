"""Generate synthetic robot logs for testing."""

import random
import json
from typing import List
from rla.core.types import LogEntry, LogLevel, Subsystem


class LogGenerator:
    """Generate synthetic log entries for testing."""

    def __init__(self, seed: int = 42):
        self.rng = random.Random(seed)

    def generate_normal_run(self, duration: float = 60.0,
                            rate: float = 10.0) -> List[LogEntry]:
        """Generate logs from a normal robot run."""
        entries = []
        t = 0.0
        dt = 1.0 / rate
        while t < duration:
            entries.extend(self._normal_tick(t))
            t += dt
        return entries

    def generate_sensor_failure_run(self, duration: float = 60.0,
                                     failure_time: float = 30.0) -> List[LogEntry]:
        """Generate logs with a sensor failure partway through."""
        entries = []
        t = 0.0
        dt = 0.1
        while t < duration:
            if t < failure_time:
                entries.extend(self._normal_tick(t))
            elif t < failure_time + 2.0:
                entries.extend(self._sensor_degradation_tick(t))
            else:
                entries.extend(self._sensor_failure_tick(t))
            t += dt
        return entries

    def generate_collision_run(self, duration: float = 60.0,
                                collision_time: float = 45.0) -> List[LogEntry]:
        """Generate logs with a collision event."""
        entries = []
        t = 0.0
        dt = 0.1
        while t < duration:
            if t < collision_time - 2.0:
                entries.extend(self._normal_tick(t))
            elif t < collision_time:
                entries.append(LogEntry(
                    timestamp=t, level=LogLevel.WARN,
                    subsystem=Subsystem.SAFETY,
                    message="proximity warning",
                    fields={"distance": max(0.1, collision_time - t)},
                ))
                entries.extend(self._normal_tick(t))
            elif abs(t - collision_time) < 0.15:
                entries.append(LogEntry(
                    timestamp=t, level=LogLevel.ERROR,
                    subsystem=Subsystem.SAFETY,
                    message="collision detected impact",
                    fields={"force": 50.0},
                ))
            else:
                entries.append(LogEntry(
                    timestamp=t, level=LogLevel.ERROR,
                    subsystem=Subsystem.CONTROL,
                    message="emergency stop active",
                    fields={},
                ))
            t += dt
        return entries

    def _normal_tick(self, t: float) -> List[LogEntry]:
        entries = []
        entries.append(LogEntry(
            timestamp=t, level=LogLevel.DEBUG,
            subsystem=Subsystem.IMU,
            message="imu reading",
            fields={"accel_x": self.rng.gauss(0, 0.1),
                  "accel_y": self.rng.gauss(0, 0.1),
                  "accel_z": 9.81 + self.rng.gauss(0, 0.05),
                  "gyro_x": self.rng.gauss(0, 0.01),
                  "gyro_y": self.rng.gauss(0, 0.01),
                  "gyro_z": self.rng.gauss(0, 0.01)},
        ))
        entries.append(LogEntry(
            timestamp=t, level=LogLevel.DEBUG,
            subsystem=Subsystem.ODOMETRY,
            message="odometry update",
            fields={"velocity": 0.5 + self.rng.gauss(0, 0.02),
                  "x": t * 0.5, "y": 0.0},
        ))
        if self.rng.random() < 0.2:
            entries.append(LogEntry(
                timestamp=t, level=LogLevel.DEBUG,
                subsystem=Subsystem.LIDAR,
                message="lidar scan",
                fields={"points": 360, "range_min": 0.3, "range_max": 10.0},
            ))
        return entries

    def _sensor_degradation_tick(self, t: float) -> List[LogEntry]:
        entries = self._normal_tick(t)
        entries.append(LogEntry(
            timestamp=t, level=LogLevel.WARN,
            subsystem=Subsystem.IMU,
            message="imu spike detected accel_x drift",
            fields={"accel_x": self.rng.gauss(0, 5.0)},
        ))
        return entries

    def _sensor_failure_tick(self, t: float) -> List[LogEntry]:
        entries = []
        entries.append(LogEntry(
            timestamp=t, level=LogLevel.ERROR,
            subsystem=Subsystem.LIDAR,
            message="lidar dropout no data stale",
            fields={},
        ))
        entries.append(LogEntry(
            timestamp=t, level=LogLevel.ERROR,
            subsystem=Subsystem.LOCALIZATION,
            message="localization uncertainty high loss",
            fields={"uncertainty": 10.0},
        ))
        return entries

    def entries_to_text(self, entries: List[LogEntry]) -> str:
        """Convert entries to text log format."""
        lines = []
        for e in entries:
            kvs = " ".join(f"{k}={v}" for k, v in (e.fields or {}).items())
            line = f"{e.timestamp:.3f} {e.level.value.upper()} [{e.subsystem.value}] {e.message}"
            if kvs:
                line += " " + kvs
            lines.append(line)
        return "\n".join(lines)

    def entries_to_json(self, entries: List[LogEntry]) -> str:
        """Convert entries to JSON-lines format."""
        lines = []
        for e in entries:
            obj = {
                "timestamp": e.timestamp,
                "level": e.level.value,
                "subsystem": e.subsystem.value,
                "message": e.message,
            }
            if e.fields:
                obj["fields"] = e.fields
            lines.append(json.dumps(obj))
        return "\n".join(lines)

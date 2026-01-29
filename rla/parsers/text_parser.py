"""Parse structured text log files."""

import re
import json
from typing import List, Optional
from rla.core.types import LogEntry, LogLevel, Subsystem

# Pattern: timestamp level [subsystem] message key=value ...
LOG_PATTERN = re.compile(
    r'^(?P<timestamp>[\d.]+)\s+'
    r'(?P<level>DEBUG|INFO|WARN|ERROR|FATAL)\s+'
    r'\[(?P<subsystem>\w+)\]\s+'
    r'(?P<message>.+)$'
)

FIELD_PATTERN = re.compile(r'(\w+)=([\w.\-+]+)')

SUBSYSTEM_MAP = {
    "nav": Subsystem.NAVIGATION,
    "navigation": Subsystem.NAVIGATION,
    "loc": Subsystem.LOCALIZATION,
    "localization": Subsystem.LOCALIZATION,
    "perception": Subsystem.PERCEPTION,
    "planning": Subsystem.PLANNING,
    "control": Subsystem.CONTROL,
    "imu": Subsystem.IMU,
    "lidar": Subsystem.LIDAR,
    "odom": Subsystem.ODOMETRY,
    "odometry": Subsystem.ODOMETRY,
    "state_machine": Subsystem.STATE_MACHINE,
    "sm": Subsystem.STATE_MACHINE,
    "safety": Subsystem.SAFETY,
    "power": Subsystem.POWER,
    "comms": Subsystem.COMMS,
}


def parse_level(s: str) -> LogLevel:
    try:
        return LogLevel(s.upper())
    except ValueError:
        return LogLevel.INFO


def parse_subsystem(s: str) -> Subsystem:
    return SUBSYSTEM_MAP.get(s.lower(), Subsystem.UNKNOWN)


def parse_fields(message: str) -> dict:
    """Extract key=value pairs from message."""
    fields = {}
    for match in FIELD_PATTERN.finditer(message):
        key = match.group(1)
        val = match.group(2)
        try:
            fields[key] = float(val)
        except ValueError:
            fields[key] = val
    return fields


def parse_line(line: str, line_number: int = 0,
               source_file: str = "") -> Optional[LogEntry]:
    """Parse a single log line."""
    line = line.strip()
    if not line:
        return None

    match = LOG_PATTERN.match(line)
    if not match:
        return None

    fields = parse_fields(match.group("message"))

    return LogEntry(
        timestamp=float(match.group("timestamp")),
        level=parse_level(match.group("level")),
        subsystem=parse_subsystem(match.group("subsystem")),
        message=match.group("message"),
        fields=fields,
        raw=line,
        line_number=line_number,
        source_file=source_file,
    )


def parse_file(filepath: str) -> List[LogEntry]:
    """Parse an entire log file."""
    entries = []
    with open(filepath, 'r') as f:
        for i, line in enumerate(f, 1):
            entry = parse_line(line, line_number=i, source_file=filepath)
            if entry is not None:
                entries.append(entry)
    return entries


def parse_text(text: str, source: str = "<string>") -> List[LogEntry]:
    """Parse log text."""
    entries = []
    for i, line in enumerate(text.strip().split('\n'), 1):
        entry = parse_line(line, line_number=i, source_file=source)
        if entry is not None:
            entries.append(entry)
    return entries

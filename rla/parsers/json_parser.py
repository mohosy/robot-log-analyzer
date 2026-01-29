"""Parse JSON-structured log files (one JSON object per line)."""

import json
from typing import List, Optional
from rla.core.types import LogEntry, LogLevel, Subsystem
from rla.parsers.text_parser import parse_level, parse_subsystem


def parse_json_line(line: str, line_number: int = 0,
                    source_file: str = "") -> Optional[LogEntry]:
    """Parse a single JSON log line."""
    line = line.strip()
    if not line:
        return None
    try:
        data = json.loads(line)
    except json.JSONDecodeError:
        return None

    timestamp = data.get("timestamp", data.get("ts", data.get("t", 0.0)))
    level = parse_level(str(data.get("level", data.get("lvl", "INFO"))))
    subsystem = parse_subsystem(str(data.get("subsystem", data.get("module", "unknown"))))
    message = str(data.get("message", data.get("msg", "")))

    # Extract fields - check for explicit "fields" or "data" key first
    reserved = {"timestamp", "ts", "t", "level", "lvl", "subsystem", "module", "message", "msg", "fields", "data"}
    fields = {}
    if "fields" in data and isinstance(data["fields"], dict):
        fields = data["fields"]
    elif "data" in data and isinstance(data["data"], dict):
        fields = data["data"]
    # Also include any non-reserved top-level keys
    fields.update({k: v for k, v in data.items() if k not in reserved})

    return LogEntry(
        timestamp=float(timestamp),
        level=level,
        subsystem=subsystem,
        message=message,
        fields=fields,
        raw=line,
        line_number=line_number,
        source_file=source_file,
    )


def parse_json_file(filepath: str) -> List[LogEntry]:
    """Parse a JSON-lines log file."""
    entries = []
    with open(filepath, 'r') as f:
        for i, line in enumerate(f, 1):
            entry = parse_json_line(line, line_number=i, source_file=filepath)
            if entry is not None:
                entries.append(entry)
    return entries


def parse_json_text(text: str, source: str = "<string>") -> List[LogEntry]:
    """Parse JSON log text."""
    entries = []
    for i, line in enumerate(text.strip().split('\n'), 1):
        entry = parse_json_line(line, line_number=i, source_file=source)
        if entry is not None:
            entries.append(entry)
    return entries

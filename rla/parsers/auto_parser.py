"""Auto-detect log format and parse."""

from typing import List
from rla.core.types import LogEntry
from rla.parsers.text_parser import parse_text, parse_file, parse_line
from rla.parsers.json_parser import parse_json_text, parse_json_file, parse_json_line


def detect_format(filepath: str) -> str:
    """Detect log format from first line."""
    with open(filepath, 'r') as f:
        first_line = f.readline().strip()
    if first_line.startswith('{'):
        return "json"
    return "text"


def auto_parse_file(filepath: str) -> List[LogEntry]:
    """Auto-detect format and parse file."""
    fmt = detect_format(filepath)
    if fmt == "json":
        return parse_json_file(filepath)
    return parse_file(filepath)


def auto_parse_text(text: str) -> List[LogEntry]:
    """Auto-detect format and parse text."""
    stripped = text.strip()
    if stripped.startswith('{'):
        return parse_json_text(text)
    return parse_text(text)

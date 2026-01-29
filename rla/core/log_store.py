"""In-memory log storage with indexing."""

from typing import List, Optional, Dict
from collections import defaultdict
from rla.core.types import LogEntry, LogLevel, Subsystem, TimeWindow


class LogStore:
    """Stores parsed log entries with subsystem and time indexing."""

    def __init__(self):
        self.entries: List[LogEntry] = []
        self._by_subsystem: Dict[Subsystem, List[LogEntry]] = defaultdict(list)
        self._by_level: Dict[LogLevel, List[LogEntry]] = defaultdict(list)

    def add(self, entry: LogEntry):
        self.entries.append(entry)
        self._by_subsystem[entry.subsystem].append(entry)
        self._by_level[entry.level].append(entry)

    def add_all(self, entries: List[LogEntry]):
        for e in entries:
            self.add(e)

    def get_by_subsystem(self, subsystem: Subsystem) -> List[LogEntry]:
        return self._by_subsystem.get(subsystem, [])

    def get_by_level(self, level: LogLevel) -> List[LogEntry]:
        return self._by_level.get(level, [])

    def get_errors(self) -> List[LogEntry]:
        return self._by_level.get(LogLevel.ERROR, []) + self._by_level.get(LogLevel.FATAL, [])

    def get_in_window(self, window: TimeWindow) -> List[LogEntry]:
        return [e for e in self.entries if window.contains(e.timestamp)]

    def get_time_range(self) -> Optional[TimeWindow]:
        if not self.entries:
            return None
        return TimeWindow(self.entries[0].timestamp, self.entries[-1].timestamp)

    def get_subsystems(self) -> List[Subsystem]:
        return list(self._by_subsystem.keys())

    def __len__(self) -> int:
        return len(self.entries)

    def count(self) -> int:
        return len(self.entries)

    def count_by_level(self) -> Dict[str, int]:
        return {level.value: len(entries) for level, entries in self._by_level.items()}

    def get_context(self, timestamp: float, window: float = 5.0) -> List[LogEntry]:
        """Get log entries within window seconds of timestamp."""
        return [e for e in self.entries
                if abs(e.timestamp - timestamp) <= window]

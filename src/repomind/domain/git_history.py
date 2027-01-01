from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FileChurn:
    path: str
    commits: int
    additions: int
    deletions: int

    @property
    def changed_lines(self) -> int:
        return self.additions + self.deletions


@dataclass(frozen=True)
class GitHistorySummary:
    since_days: int
    commit_count: int
    files_changed: int
    additions: int
    deletions: int
    hotspots: tuple[FileChurn, ...]

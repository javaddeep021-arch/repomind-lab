from __future__ import annotations

import subprocess
from collections import defaultdict
from pathlib import Path

from repomind.domain.git_history import FileChurn, GitHistorySummary


def analyze_git_history(root: str | Path, since_days: int = 90, limit: int = 10) -> GitHistorySummary:
    """Summarize committed file churn using Git's numstat output, without changing the repo."""
    if type(since_days) is not int or since_days < 1:
        raise ValueError("since_days must be a positive integer")
    if type(limit) is not int or limit < 1:
        raise ValueError("limit must be a positive integer")

    command = [
        "git", "-C", str(Path(root).resolve()), "log", f"--since={since_days}.days",
        "--pretty=format:COMMIT", "--numstat", "--no-renames",
    ]
    try:
        completed = subprocess.run(
            command, check=False, capture_output=True, text=True, encoding="utf-8", errors="replace"
        )
    except OSError as error:
        raise ValueError(f"Could not execute Git: {error}") from error
    if completed.returncode:
        detail = completed.stderr.strip() or "not a Git repository"
        raise ValueError(f"Could not read Git history: {detail}")

    commits, totals, additions, deletions = _parse_numstat(completed.stdout)

    files = [FileChurn(path, values[0], values[1], values[2]) for path, values in totals.items()]
    files.sort(key=lambda item: (-item.changed_lines, -item.commits, item.path))
    return GitHistorySummary(
        since_days=since_days,
        commit_count=commits,
        files_changed=len(files),
        additions=additions,
        deletions=deletions,
        hotspots=tuple(files[:limit]),
    )


def _parse_numstat(output: str) -> tuple[int, dict[str, list[int]], int, int]:
    commits = 0
    totals: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0])
    additions = deletions = 0
    for line in output.splitlines():
        if line == "COMMIT":
            commits += 1
            continue
        fields = line.split("\t", 2)
        if len(fields) != 3:
            continue
        added, removed, path = fields
        # Binary files use '-' for both counts and are excluded from line churn.
        if not added.isdigit() or not removed.isdigit():
            continue
        added_count, removed_count = int(added), int(removed)
        item = totals[path]
        item[0] += 1
        item[1] += added_count
        item[2] += removed_count
        additions += added_count
        deletions += removed_count
    return commits, totals, additions, deletions

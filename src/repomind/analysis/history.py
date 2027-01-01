from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from repomind.domain.models import AnalysisResult

HISTORY_SCHEMA_VERSION = 1


def build_history_snapshot(result: AnalysisResult, root: str | Path, health_score: int) -> dict[str, Any]:
    """Build a compact, stable snapshot for longitudinal repository tracking."""
    severities = Counter(item.severity.value for item in result.findings)
    return {
        "schema_version": HISTORY_SCHEMA_VERSION,
        "root": str(Path(root).expanduser().resolve()),
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "health_score": health_score,
        "file_count": len(result.files),
        "total_lines": sum(item.line_count for item in result.files),
        "finding_count": len(result.findings),
        "findings_by_severity": {
            name: severities.get(name, 0) for name in ("error", "warning", "info")
        },
    }


def _validate_history_identity(item: dict[str, Any], number: int) -> None:
    required = (
        "root", "recorded_at", "health_score", "file_count", "total_lines",
        "finding_count", "findings_by_severity",
    )
    if item.get("schema_version") != HISTORY_SCHEMA_VERSION:
        raise ValueError(f"Unsupported or invalid history record on line {number}.")
    if any(key not in item for key in required):
        raise ValueError(f"History record on line {number} is missing required fields.")
    if not isinstance(item["root"], str) or not isinstance(item["recorded_at"], str):
        raise ValueError(f"History record on line {number} has invalid identity fields.")


def _validate_history_metrics(item: dict[str, Any], number: int) -> None:
    for key in ("health_score", "file_count", "total_lines", "finding_count"):
        if type(item[key]) is not int or item[key] < 0:
            raise ValueError(f"History record on line {number} has invalid {key}.")
    if item["health_score"] > 100 or not isinstance(item["findings_by_severity"], dict):
        raise ValueError(f"History record on line {number} has invalid metrics.")
    severity_counts = item["findings_by_severity"]
    if any(type(value) is not int or value < 0 for value in severity_counts.values()):
        raise ValueError(f"History record on line {number} has invalid severity counts.")


def _parse_history_line(line: str, number: int) -> dict[str, Any]:
    try:
        item = json.loads(line)
    except json.JSONDecodeError as error:
        raise ValueError(f"Invalid history JSON on line {number}: {error.msg}") from error
    if not isinstance(item, dict):
        raise ValueError(f"Unsupported or invalid history record on line {number}.")
    _validate_history_identity(item, number)
    _validate_history_metrics(item, number)
    return item


def load_history(path: str | Path) -> list[dict[str, Any]]:
    """Read and validate an append-only JSONL history file."""
    history_path = Path(path).expanduser()
    if not history_path.exists():
        return []
    try:
        lines = history_path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as error:
        raise ValueError(f"Could not read history '{history_path}': {error}") from error
    return [_parse_history_line(line, number) for number, line in enumerate(lines, 1) if line.strip()]


def record_history(path: str | Path, snapshot: dict[str, Any]) -> dict[str, Any] | None:
    """Append a snapshot and return its comparison with the latest matching repository run."""
    history_path = Path(path).expanduser()
    snapshots = load_history(history_path)
    previous = next((item for item in reversed(snapshots) if item["root"] == snapshot["root"]), None)
    history_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with history_path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(snapshot, sort_keys=True) + "\n")
    except OSError as error:
        raise ValueError(f"Could not write history '{history_path}': {error}") from error
    if previous is None:
        return {"previous_run": False, "recorded_runs": sum(item["root"] == snapshot["root"] for item in snapshots) + 1}
    return {
        "previous_run": True,
        "recorded_runs": sum(item["root"] == snapshot["root"] for item in snapshots) + 1,
        "previous_recorded_at": previous["recorded_at"],
        "current_recorded_at": snapshot["recorded_at"],
        "health_score_delta": snapshot["health_score"] - previous["health_score"],
        "finding_count_delta": snapshot["finding_count"] - previous["finding_count"],
        "file_count_delta": snapshot["file_count"] - previous["file_count"],
        "total_lines_delta": snapshot["total_lines"] - previous["total_lines"],
    }

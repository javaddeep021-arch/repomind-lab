import json

import pytest

from repomind.analysis.history import build_history_snapshot, load_history, record_history
from repomind.domain.models import AnalysisResult, Finding, SourceFile
from repomind.domain.rules import Severity


def test_history_records_and_compares_repository_snapshots(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    history = tmp_path / "state" / "history.jsonl"
    first_result = AnalysisResult(files=[SourceFile(root / "a.py", "python", 4)])
    first = build_history_snapshot(first_result, root, 95)
    initial = record_history(history, first)
    assert initial == {"previous_run": False, "recorded_runs": 1}

    second_result = AnalysisResult(
        files=[SourceFile(root / "a.py", "python", 6)],
        findings=[Finding("SIZE001", "large", "a.py", severity=Severity.WARNING)],
    )
    second = build_history_snapshot(second_result, root, 95)
    comparison = record_history(history, second)

    assert comparison["previous_run"] is True
    assert comparison["recorded_runs"] == 2
    assert comparison["health_score_delta"] == 0
    assert comparison["finding_count_delta"] == 1
    assert comparison["total_lines_delta"] == 2
    assert len(load_history(history)) == 2


def test_history_keeps_repository_timelines_separate(tmp_path):
    history = tmp_path / "history.jsonl"
    first = build_history_snapshot(AnalysisResult(), tmp_path / "one", 100)
    second = build_history_snapshot(AnalysisResult(), tmp_path / "two", 90)
    record_history(history, first)
    comparison = record_history(history, second)
    assert comparison["previous_run"] is False
    assert comparison["recorded_runs"] == 1


def test_history_rejects_malformed_records_without_appending(tmp_path):
    history = tmp_path / "history.jsonl"
    history.write_text('{bad json}\n', encoding="utf-8")
    snapshot = build_history_snapshot(AnalysisResult(), tmp_path, 100)
    with pytest.raises(ValueError, match="Invalid history JSON on line 1"):
        record_history(history, snapshot)
    assert history.read_text(encoding="utf-8") == '{bad json}\n'


def test_history_rejects_unsupported_schema(tmp_path):
    history = tmp_path / "history.jsonl"
    history.write_text(json.dumps({"schema_version": 9}) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Unsupported or invalid history record"):
        load_history(history)


def test_history_rejects_non_object_and_invalid_severity_counts(tmp_path):
    history = tmp_path / "history.jsonl"
    history.write_text('[]\n', encoding="utf-8")
    with pytest.raises(ValueError, match="Unsupported or invalid history record"):
        load_history(history)

    snapshot = build_history_snapshot(AnalysisResult(), tmp_path, 100)
    snapshot["findings_by_severity"]["warning"] = -1
    history.write_text(json.dumps(snapshot) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="invalid severity counts"):
        load_history(history)

import json

import pytest

from repomind.analysis.baseline import compare_with_baseline, load_baseline
from repomind.domain.models import AnalysisResult, Finding


def _finding(rule_id, path, message, line=1):
    return {"rule_id": rule_id, "file_path": path, "message": message,
            "line": line, "severity": "warning"}


def test_baseline_comparison_detects_new_resolved_and_ignores_line_shifts():
    baseline = {
        "schema_version": 1,
        "health_score": 85,
        "findings": [
            _finding("ARCH001", "src/app.py", "wrong dependency", 10),
            _finding("CYC001", "src/old.py", "cycle remains", 3),
        ],
    }
    current = AnalysisResult(findings=[
        Finding("ARCH001", "wrong dependency", "src/app.py", line=27, severity="warning"),
        Finding("PY002", "invalid syntax", "src/new.py", line=4, severity="warning"),
    ])

    result = compare_with_baseline(current, 90, baseline)

    assert result["health_score_delta"] == 5
    assert result["new_finding_count"] == 1
    assert result["resolved_finding_count"] == 1
    assert result["new_findings"][0]["rule_id"] == "PY002"
    assert result["resolved_findings"][0]["rule_id"] == "CYC001"


def test_baseline_comparison_preserves_duplicate_finding_counts():
    baseline = {"schema_version": 1, "health_score": 90,
                "findings": [_finding("X001", "a.py", "same") ]}
    current = AnalysisResult(findings=[
        Finding("X001", "same", "a.py", severity="warning"),
        Finding("X001", "same", "a.py", severity="warning"),
    ])
    result = compare_with_baseline(current, 80, baseline)
    assert result["new_finding_count"] == 1
    assert result["resolved_finding_count"] == 0


def test_load_baseline_rejects_unsupported_schema_and_invalid_score(tmp_path):
    path = tmp_path / "baseline.json"
    path.write_text(json.dumps({"schema_version": 2, "health_score": 90, "findings": []}))
    with pytest.raises(ValueError, match="Unsupported baseline schema_version"):
        load_baseline(path)
    path.write_text(json.dumps({"schema_version": 1, "health_score": 101, "findings": []}))
    with pytest.raises(ValueError, match="health_score"):
        load_baseline(path)


def test_load_baseline_requires_finding_identity_fields(tmp_path):
    path = tmp_path / "baseline.json"
    path.write_text(json.dumps({"schema_version": 1, "health_score": 90,
                                "findings": [{"rule_id": "X001"}]}))
    with pytest.raises(ValueError, match="missing rule_id, file_path, or message"):
        load_baseline(path)

import pytest

from repomind.analysis.health import calculate_health_score, health_label
from repomind.domain.models import AnalysisResult, Finding


def test_health_score_starts_at_100_without_findings():
    assert calculate_health_score(AnalysisResult()) == 100


def test_health_score_applies_severity_penalties():
    result = AnalysisResult(findings=[
        Finding("A", "error", "a.py", severity="error"),
        Finding("B", "warning", "b.py", severity="warning"),
        Finding("C", "info", "c.py", severity="info"),
    ])
    assert calculate_health_score(result) == 84


def test_health_score_never_drops_below_zero():
    result = AnalysisResult(findings=[
        Finding(str(index), "error", "a.py", severity="error")
        for index in range(15)
    ])
    assert calculate_health_score(result) == 0


@pytest.mark.parametrize(
    ("score", "label"),
    [
        (100, "excellent"),
        (90, "excellent"),
        (89, "good"),
        (75, "good"),
        (74, "needs attention"),
        (50, "needs attention"),
        (49, "critical"),
        (0, "critical"),
    ],
)
def test_health_label_boundaries(score, label):
    assert health_label(score) == label


def test_health_label_rejects_out_of_range_scores():
    with pytest.raises(ValueError):
        health_label(101)

import pytest

from repomind.analysis.coupling_rules import check_coupling_hotspots
from repomind.domain.models import ModuleMetrics


def test_flags_modules_at_or_above_combined_coupling_threshold():
    metrics = [
        ModuleMetrics("balanced.py", fan_in=4, fan_out=4),
        ModuleMetrics("hub.py", fan_in=8, fan_out=1),
        ModuleMetrics("small.py", fan_in=3, fan_out=4),
    ]
    findings = check_coupling_hotspots(metrics, warning_threshold=8)
    assert [item.file_path for item in findings] == ["balanced.py", "hub.py"]
    assert all(item.rule_id == "COUPLING001" for item in findings)
    assert "fan-in 8 + fan-out 1 = 9" in findings[1].message


def test_coupling_threshold_must_be_positive_integer():
    with pytest.raises(ValueError, match="positive integer"):
        check_coupling_hotspots([], warning_threshold=0)
    with pytest.raises(ValueError, match="positive integer"):
        check_coupling_hotspots([], warning_threshold=True)


def test_module_coupling_score_is_sum_of_unique_degrees():
    assert ModuleMetrics("module.py", fan_in=2, fan_out=5).coupling_score == 7

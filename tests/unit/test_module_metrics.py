from pathlib import Path

from repomind.analysis.module_metrics import calculate_module_metrics
from repomind.domain.models import Dependency, SourceFile


def test_calculates_unique_fan_in_and_fan_out():
    files = [
        SourceFile(Path("a.py"), "python", 3),
        SourceFile(Path("b.py"), "python", 4),
        SourceFile(Path("c.py"), "python", 5),
        SourceFile(Path("notes.txt"), "text", 1),
    ]
    edges = [
        Dependency("a.py", "b.py", "internal-python-import"),
        Dependency("a.py", "b.py", "internal-python-import"),
        Dependency("c.py", "b.py", "internal-python-import"),
        Dependency("b.py", "c.py", "internal-python-import"),
        Dependency("a.py", "external.py", "python-import"),
    ]

    metrics = calculate_module_metrics(files, edges)

    assert [(item.file_path, item.fan_in, item.fan_out) for item in metrics] == [
        ("a.py", 0, 1),
        ("b.py", 2, 1),
        ("c.py", 1, 1),
    ]


def test_empty_dependencies_produce_zero_metrics():
    files = [SourceFile(Path("pkg/main.py"), "python", 1)]
    metrics = calculate_module_metrics(files, [])

    assert len(metrics) == 1
    assert metrics[0].fan_in == 0
    assert metrics[0].fan_out == 0


def test_module_metrics_json_includes_combined_coupling_score():
    from repomind.domain.models import AnalysisResult, ModuleMetrics

    report = AnalysisResult(module_metrics=[ModuleMetrics("pkg/a.py", 3, 4)]).to_dict()
    assert report["module_metrics"] == [{
        "file_path": "pkg/a.py", "fan_in": 3, "fan_out": 4, "coupling_score": 7,
    }]


def test_excludes_conventional_test_modules_from_production_coupling_metrics():
    files = [
        SourceFile(Path("src/pkg/core.py"), "python", 4),
        SourceFile(Path("tests/test_core.py"), "python", 3),
        SourceFile(Path("src/pkg/core_test.py"), "python", 2),
        SourceFile(Path("src/pkg/test_helper.py"), "python", 2),
    ]
    edges = [
        Dependency("tests/test_core.py", "src/pkg/core.py"),
        Dependency("src/pkg/core_test.py", "src/pkg/core.py"),
        Dependency("src/pkg/test_helper.py", "src/pkg/core.py"),
    ]
    metrics = calculate_module_metrics(files, edges)
    assert [(item.file_path, item.fan_in, item.fan_out) for item in metrics] == [
        ("src/pkg/core.py", 0, 0),
    ]

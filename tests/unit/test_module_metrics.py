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

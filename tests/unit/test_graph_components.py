from pathlib import Path

import pytest

from repomind.analysis.graph_components import check_highly_connected_components
from repomind.domain.models import Dependency, SourceFile


def _files(*paths: str) -> list[SourceFile]:
    return [SourceFile(Path(path), "python", 10) for path in paths]


def test_reports_dense_strongly_connected_component():
    files = _files("a.py", "b.py", "c.py", "outside.py")
    edges = [
        Dependency("a.py", "b.py"), Dependency("b.py", "a.py"),
        Dependency("a.py", "c.py"), Dependency("c.py", "a.py"),
        Dependency("b.py", "c.py"), Dependency("c.py", "b.py"),
        Dependency("outside.py", "a.py"),
    ]

    findings = check_highly_connected_components(files, edges)

    assert len(findings) == 1
    assert findings[0].rule_id == "GRAPH001"
    assert findings[0].file_path == "a.py"
    assert "3 mutually reachable modules" in findings[0].message
    assert "density 100%" in findings[0].message


def test_sparse_cycle_remains_a_cycle_but_not_a_dense_component():
    files = _files("a.py", "b.py", "c.py", "d.py")
    edges = [
        Dependency("a.py", "b.py"), Dependency("b.py", "c.py"),
        Dependency("c.py", "d.py"), Dependency("d.py", "a.py"),
    ]
    assert check_highly_connected_components(files, edges) == []


def test_excludes_test_modules_from_production_components():
    files = _files("pkg/a.py", "pkg/b.py", "pkg/c.py", "tests/test_graph.py")
    edges = [
        Dependency("pkg/a.py", "pkg/b.py"), Dependency("pkg/b.py", "pkg/a.py"),
        Dependency("pkg/a.py", "pkg/c.py"), Dependency("pkg/c.py", "pkg/a.py"),
        Dependency("pkg/b.py", "pkg/c.py"), Dependency("pkg/c.py", "pkg/b.py"),
        Dependency("tests/test_graph.py", "pkg/a.py"),
        Dependency("pkg/a.py", "tests/test_graph.py"),
    ]
    findings = check_highly_connected_components(files, edges)
    assert len(findings) == 1
    assert "3 mutually reachable modules" in findings[0].message


def test_honors_minimum_size_and_density():
    files = _files("a.py", "b.py", "c.py")
    edges = [
        Dependency("a.py", "b.py"), Dependency("b.py", "a.py"),
        Dependency("b.py", "c.py"), Dependency("c.py", "b.py"),
    ]
    assert check_highly_connected_components(files, edges, min_component_size=4) == []
    assert check_highly_connected_components(files, edges, min_density=0.8) == []
    assert len(check_highly_connected_components(files, edges, min_density=0.5)) == 1


@pytest.mark.parametrize("kwargs", [
    {"min_component_size": 1},
    {"min_component_size": True},
    {"min_density": 0},
    {"min_density": 1.1},
    {"min_density": True},
])
def test_rejects_invalid_graph_thresholds(kwargs):
    with pytest.raises(ValueError):
        check_highly_connected_components([], [], **kwargs)


def test_handles_large_component_without_recursive_traversal():
    size = 1200
    files = _files(*(f"module_{index}.py" for index in range(size)))
    edges = [
        Dependency(f"module_{index}.py", f"module_{(index + 1) % size}.py")
        for index in range(size)
    ]
    assert check_highly_connected_components(
        files, edges, min_component_size=size, min_density=0.001
    ) == []

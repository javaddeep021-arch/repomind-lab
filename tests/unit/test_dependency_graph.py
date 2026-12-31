from pathlib import Path

from repomind.domain.models import Dependency
from repomind.reporting.dependency_graph import (
    dependency_graph_data,
    render_dependency_graph_dot,
)


def test_graph_data_is_sorted_and_contains_internal_edges_only():
    dependencies = [
        Dependency("z.py", "a.py", "internal-python-import"),
        Dependency("x.py", "external", "python-import"),
    ]
    assert dependency_graph_data(dependencies) == {
        "nodes": ["a.py", "z.py"],
        "edges": [{"source": "z.py", "target": "a.py"}],
    }


def test_dot_export_contains_nodes_and_edges():
    dependencies = [
        Dependency("app.py", "core.py", "internal-python-import"),
    ]
    dot = render_dependency_graph_dot(dependencies)
    assert 'digraph RepoMind {' in dot
    assert '"app.py" -> "core.py";' in dot


def test_cli_writes_graph_dot_file(tmp_path, monkeypatch, capsys):
    from repomind.cli.main import main

    (tmp_path / "app.py").write_text("from core import run\n", encoding="utf-8")
    (tmp_path / "core.py").write_text("def run(): pass\n", encoding="utf-8")
    output = tmp_path / "reports" / "graph.dot"
    monkeypatch.setattr(
        "sys.argv",
        ["repomind", "analyze", str(tmp_path), "--graph-dot", str(output)],
    )
    assert main() == 0
    assert output.exists()
    assert '"app.py" -> "core.py";' in output.read_text(encoding="utf-8")
    assert "Dependency graph written" in capsys.readouterr().out

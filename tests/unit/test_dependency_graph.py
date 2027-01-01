from pathlib import Path

from repomind.domain.models import Dependency
from repomind.reporting.dependency_graph import (
    dependency_graph_data,
    render_dependency_graph_dot,
)


def test_graph_data_sorts_resolved_internal_dependencies():
    dependencies = [
        Dependency("z.py", "a.py", "internal-python-import"),
        Dependency("b.py", "c.py", "internal-python-import"),
    ]
    assert dependency_graph_data(dependencies) == {
        "nodes": ["a.py", "b.py", "c.py", "z.py"],
        "edges": [
            {"source": "b.py", "target": "c.py"},
            {"source": "z.py", "target": "a.py"},
        ],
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


def test_svg_export_contains_nodes_edges_and_escapes_labels():
    from repomind.reporting.dependency_graph import render_dependency_graph_svg

    svg = render_dependency_graph_svg([
        Dependency("pkg/a&b.py", "pkg/target.py", "internal-python-import")
    ])
    assert '<svg' in svg
    assert 'pkg/a&amp;b.py' in svg
    assert 'marker-end="url(#repo-arrow)"' in svg


def test_svg_export_handles_empty_dependencies():
    from repomind.reporting.dependency_graph import render_dependency_graph_svg

    assert "No internal dependencies" in render_dependency_graph_svg([])


def test_html_report_embeds_dependency_graph():
    from repomind.domain.models import AnalysisResult
    from repomind.reporting.html import render_html_report

    result = AnalysisResult(dependencies=[
        Dependency("pkg/source.py", "pkg/target.py", "internal-python-import")
    ])
    report = render_html_report(result, ".")
    assert "<h2>Dependency graph</h2>" in report
    assert 'class="dependency-graph"' in report
    assert "pkg/source.py" in report


def test_svg_nodes_link_to_module_details():
    from repomind.reporting.dependency_graph import render_dependency_graph_svg

    svg = render_dependency_graph_svg([
        Dependency("pkg/a.py", "pkg/b.py", "internal-python-import")
    ])
    assert 'href="#module-0"' in svg
    assert 'href="#module-1"' in svg


def test_html_report_renders_clickable_module_details():
    from repomind.domain.models import AnalysisResult, ModuleMetrics
    from repomind.reporting.html import render_html_report

    result = AnalysisResult(
        dependencies=[
            Dependency("pkg/a.py", "pkg/b.py", "internal-python-import"),
            Dependency("pkg/b.py", "pkg/a.py", "internal-python-import"),
        ],
        module_metrics=[ModuleMetrics("pkg/a.py", fan_in=1, fan_out=1)],
    )
    report = render_html_report(result, ".")
    assert 'id="module-0"' in report
    assert "Imported by:" in report
    assert "Imports:" in report
    assert "Fan-in:" in report


def test_graph_data_deduplicates_repeated_import_edges():
    dependencies = [
        Dependency("pkg/a.py", "pkg/b.py", "internal-python-import"),
        Dependency("pkg/a.py", "pkg/b.py", "internal-python-import"),
    ]
    assert dependency_graph_data(dependencies) == {
        "nodes": ["pkg/a.py", "pkg/b.py"],
        "edges": [{"source": "pkg/a.py", "target": "pkg/b.py"}],
    }

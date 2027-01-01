from pathlib import Path

from repomind.domain.models import AnalysisResult, Dependency, Finding, FunctionComplexity, SourceFile
from repomind.reporting import contracts
from repomind.reporting.contracts import build_report_context
from repomind.reporting.html import render_html_report
from repomind.reporting.markdown import render_markdown_report


def test_report_context_centralizes_sorting_and_health(tmp_path):
    result = AnalysisResult(
        files=[SourceFile(Path("z.py"), "python", 4), SourceFile(Path("a.py"), "python", 2)],
        dependencies=[
            Dependency("z.py", "b.py", "internal-python-import"),
            Dependency("a.py", "external", "python-import"),
        ],
        findings=[
            Finding("Z001", "later", "z.py", 3, "warning"),
            Finding("A001", "earlier", "a.py", 1, "error"),
        ],
        complexity=[
            FunctionComplexity("zebra", "z.py", 1, 2, 12),
            FunctionComplexity("alpha", "a.py", 1, 2, 2),
        ],
    )

    context = build_report_context(result, tmp_path)

    assert context.total_lines == 6
    assert context.languages == (("python", 2),)
    assert [item.file_path for item in context.findings] == ["a.py", "z.py"]
    assert [item.name for item in context.complexity] == ["alpha", "zebra"]
    assert len(context.raw_imports) == 1
    assert len(context.internal_dependencies) == 1
    assert context.health_score == 85
    assert context.health_label == "good"


def test_renderers_reuse_supplied_context_without_recomputing_health(tmp_path, monkeypatch):
    result = AnalysisResult(
        files=[SourceFile(Path("sample.py"), "python", 1)],
        findings=[Finding("TEST", "warning", "sample.py", severity="warning")],
    )
    context = build_report_context(result, tmp_path)

    def fail_if_recomputed(_result):
        raise AssertionError("health score should be computed only once")

    monkeypatch.setattr(contracts, "calculate_health_score", fail_if_recomputed)
    markdown = render_markdown_report(result, tmp_path, context)
    html = render_html_report(result, tmp_path, context)

    assert f"{context.health_score}/100 ({context.health_label})" in markdown
    assert f"{context.health_score}/100" in html
    assert "TEST" in markdown and "TEST" in html


def test_pdf_renderer_reuses_supplied_report_context(tmp_path, monkeypatch):
    import pytest

    pytest.importorskip("reportlab")
    from repomind.reporting import contracts
    from repomind.reporting.pdf import render_pdf_report

    result = AnalysisResult(findings=[Finding("TEST", "warning", "sample.py", severity="warning")])
    context = build_report_context(result, tmp_path)

    def fail_if_recomputed(_result):
        raise AssertionError("health score should be computed only once")

    monkeypatch.setattr(contracts, "calculate_health_score", fail_if_recomputed)
    output = render_pdf_report(result, tmp_path, tmp_path / "report.pdf", context)
    assert output.read_bytes().startswith(b"%PDF-")

from pathlib import Path

from repomind.domain.models import AnalysisResult, Dependency, Finding, SourceFile, Symbol
from repomind.reporting.markdown import render_markdown_report


def test_markdown_report_includes_summary_findings_symbols_and_dependencies(tmp_path):
    result = AnalysisResult(
        files=[SourceFile(Path("src/app.py"), "python", 12)],
        dependencies=[Dependency("src/app.py", "src/core.py", "internal-python-import")],
        findings=[Finding("ARCH001", "Circular dependency detected.", "src/app.py", 4, "warning")],
        symbols=[Symbol("Service", "class", "src/app.py", 2, 8)],
    )

    report = render_markdown_report(result, tmp_path)

    assert "**Source files:** 1" in report
    assert "**Total lines:** 12" in report
    assert "**Python symbols:** 1" in report
    assert "ARCH001" in report
    assert "src/app.py:4" in report
    assert "**class** `Service`" in report
    assert "`src/app.py` → `src/core.py`" in report


def test_markdown_report_handles_empty_repository(tmp_path):
    report = render_markdown_report(AnalysisResult(), tmp_path)
    assert "No supported source files found." in report
    assert "No Python classes or functions detected." in report
    assert "No findings." in report
    assert "No internal Python dependencies detected." in report

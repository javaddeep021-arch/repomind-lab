from repomind.domain.models import AnalysisResult, Dependency, Finding, SourceFile
from repomind.reporting.markdown import render_markdown_report
from pathlib import Path


def test_markdown_report_includes_summary_findings_and_dependencies(tmp_path):
    result = AnalysisResult(
        files=[SourceFile(Path("src/app.py"), "python", 12)],
        dependencies=[Dependency("src/app.py", "src/core.py", "internal-python-import")],
        findings=[Finding("ARCH001", "Circular dependency detected.", "src/app.py", 4, "warning")],
    )

    report = render_markdown_report(result, tmp_path)

    assert "**Source files:** 1" in report
    assert "**Total lines:** 12" in report
    assert "ARCH001" in report
    assert "src/app.py:4" in report
    assert "`src/app.py` → `src/core.py`" in report


def test_markdown_report_handles_empty_repository(tmp_path):
    report = render_markdown_report(AnalysisResult(), tmp_path)
    assert "No supported source files found." in report
    assert "No findings." in report
    assert "No internal Python dependencies detected." in report

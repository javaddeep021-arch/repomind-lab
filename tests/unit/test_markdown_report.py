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



def test_markdown_report_includes_sorted_function_complexity(tmp_path):
    from repomind.domain.models import FunctionComplexity

    result = AnalysisResult(complexity=[
        FunctionComplexity("zebra", "z.py", 1, 2, 12),
        FunctionComplexity("alpha", "a.py", 4, 6, 3),
    ])

    report = render_markdown_report(result, tmp_path)

    assert "## Function complexity" in report
    assert "**Functions analyzed for complexity:** 2" in report
    assert "| Function | Location | Score | Level |" in report
    assert "| `alpha` | `a.py:4-6` | 3 | low |" in report
    assert "| `zebra` | `z.py:1-2` | 12 | high |" in report
    assert report.index("`a.py:4-6`") < report.index("`z.py:1-2`")


def test_markdown_report_shows_empty_complexity_state(tmp_path):
    report = render_markdown_report(AnalysisResult(), tmp_path)
    assert "**Functions analyzed for complexity:** 0" in report
    assert "No Python functions analyzed for complexity." in report

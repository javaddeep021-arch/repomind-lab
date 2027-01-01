from pathlib import Path

import pytest

from repomind.domain.models import AnalysisResult, ModuleMetrics, SourceFile
from repomind.reporting.pdf import render_pdf_report


def test_pdf_report_writes_valid_document(tmp_path):
    pytest.importorskip("reportlab")
    result = AnalysisResult(
        files=[SourceFile(Path("sample.py"), "Python", 12)],
        module_metrics=[ModuleMetrics("sample.py", 1, 2)],
    )
    output = render_pdf_report(result, tmp_path, tmp_path / "reports" / "report.pdf")
    assert output.is_file()
    assert output.read_bytes().startswith(b"%PDF-")


def test_pdf_report_escapes_finding_text(tmp_path):
    pytest.importorskip("reportlab")
    from repomind.domain.models import Finding

    result = AnalysisResult(findings=[Finding("TEST", "unsafe <tag>", "sample.py")])
    output = render_pdf_report(result, tmp_path, tmp_path / "report.pdf")
    assert output.read_bytes().startswith(b"%PDF-")

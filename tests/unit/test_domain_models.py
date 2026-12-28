from pathlib import Path

from repomind.domain.models import (
    AnalysisResult,
    Dependency,
    Finding,
    SourceFile,
)


def test_source_file_creation():
    file = SourceFile(
        path=Path("main.py"),
        language="python",
        line_count=20,
    )

    assert file.path == Path("main.py")
    assert file.language == "python"
    assert file.line_count == 20


def test_dependency_creation():
    dependency = Dependency(
        source="main",
        target="utils",
    )

    assert dependency.source == "main"
    assert dependency.target == "utils"
    assert dependency.kind == "import"


def test_finding_creation():
    finding = Finding(
        rule_id="ARCH001",
        message="Circular dependency detected",
        file_path="main.py",
        line=12,
        severity="warning",
    )

    assert finding.rule_id == "ARCH001"
    assert finding.line == 12
    assert finding.severity == "warning"


def test_analysis_result_starts_empty():
    result = AnalysisResult()

    assert result.files == []
    assert result.dependencies == []
    assert result.findings == []

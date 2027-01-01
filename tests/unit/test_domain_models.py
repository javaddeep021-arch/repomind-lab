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



def test_function_complexity_is_immutable_and_analysis_result_starts_empty():
    from dataclasses import FrozenInstanceError

    import pytest

    from repomind.domain.models import FunctionComplexity

    item = FunctionComplexity(
        name="Service.run",
        file_path="src/service.py",
        line=4,
        end_line=9,
        score=3,
    )
    assert (item.name, item.file_path, item.line, item.end_line, item.score) == (
        "Service.run", "src/service.py", 4, 9, 3
    )
    with pytest.raises(FrozenInstanceError):
        item.score = 4
    assert AnalysisResult().complexity == []



def test_function_complexity_levels_follow_thresholds():
    from repomind.domain.models import FunctionComplexity

    expected = {1: "low", 5: "low", 6: "moderate", 10: "moderate",
                11: "high", 20: "high", 21: "very high"}
    for score, level in expected.items():
        item = FunctionComplexity("sample", "sample.py", 1, 1, score)
        assert item.level == level

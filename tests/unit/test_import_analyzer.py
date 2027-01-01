from pathlib import Path

from repomind.application.use_cases.analyze_repository import analyze_repository
from repomind.domain.models import SourceFile
from repomind.infrastructure.python_ast.import_analyzer import analyze_python_imports


def test_extracts_regular_and_relative_imports(tmp_path: Path):
    (tmp_path / "app.py").write_text(
        "import json\nimport os.path as path\nfrom .core import Engine\n",
        encoding="utf-8",
    )
    files = [SourceFile(Path("app.py"), "python", 3)]
    dependencies, findings = analyze_python_imports(tmp_path, files)
    assert [(item.target, item.kind) for item in dependencies] == [
        ("json", "python-import"),
        ("os.path", "python-import"),
        (".core", "python-import-from"),
    ]
    assert findings == []


def test_reports_syntax_error_without_crashing(tmp_path: Path):
    (tmp_path / "broken.py").write_text("def broken(:\n", encoding="utf-8")
    result = analyze_repository(tmp_path)
    assert result.dependencies == []
    assert len(result.findings) == 1
    assert result.findings[0].rule_id == "PY002"
    assert result.findings[0].line == 1


def test_analysis_does_not_execute_python_code(tmp_path: Path):
    marker = tmp_path / "should-not-exist"
    (tmp_path / "danger.py").write_text(
        "from pathlib import Path\nPath(" + repr(str(marker)) + ").touch()\n",
        encoding="utf-8",
    )
    analyze_repository(tmp_path)
    assert not marker.exists()


def test_repository_analysis_reports_high_complexity_functions(tmp_path: Path):
    branches = "\n".join(f"    if value == {index}:\n        value += 1" for index in range(11))
    (tmp_path / "complex.py").write_text(
        f"def complicated(value):\n{branches}\n    return value\n",
        encoding="utf-8",
    )

    result = analyze_repository(tmp_path)

    findings = [item for item in result.findings if item.rule_id == "COMPLEXITY001"]
    assert len(findings) == 1
    assert findings[0].file_path == "complex.py"
    assert findings[0].line == 1
    assert findings[0].severity == "warning"


def test_non_python_files_are_ignored_by_ast_analyzer(tmp_path: Path):
    dependencies, findings = analyze_python_imports(
        tmp_path, [SourceFile(Path("app.js"), "javascript", 1)]
    )
    assert dependencies == []
    assert findings == []


def test_repository_result_keeps_raw_imports_separate_from_resolved_edges(tmp_path):
    (tmp_path / "app.py").write_text("import json\nfrom core import run\n", encoding="utf-8")
    (tmp_path / "core.py").write_text("def run(): pass\n", encoding="utf-8")

    result = analyze_repository(tmp_path)

    assert len(result.raw_imports) == 2
    assert all(item.kind != "internal-python-import" for item in result.imports)
    assert [(item.source, item.target) for item in result.dependencies] == [
        ("app.py", "core.py")
    ]

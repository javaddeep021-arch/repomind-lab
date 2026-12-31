from pathlib import Path

from repomind.domain.models import SourceFile
from repomind.infrastructure.python_ast.symbol_analyzer import analyze_python_symbols


def test_extracts_classes_functions_methods_and_async_functions(tmp_path: Path):
    source = tmp_path / "sample.py"
    source.write_text(
        "class Service:\n"
        "    def run(self):\n"
        "        return 1\n\n"
        "async def fetch_data():\n"
        "    return None\n\n"
        "def helper():\n"
        "    pass\n",
        encoding="utf-8",
    )
    files = [SourceFile(Path("sample.py"), "python", 8)]

    symbols = analyze_python_symbols(tmp_path, files)

    assert [(item.name, item.kind, item.parent) for item in symbols] == [
        ("Service", "class", None),
        ("run", "method", "Service"),
        ("fetch_data", "function", None),
        ("helper", "function", None),
    ]
    assert symbols[0].line == 1
    assert symbols[0].end_line == 3


def test_skips_invalid_python_files(tmp_path: Path):
    (tmp_path / "broken.py").write_text("def broken(:\n", encoding="utf-8")
    files = [SourceFile(Path("broken.py"), "python", 1)]
    assert analyze_python_symbols(tmp_path, files) == []


def test_ignores_non_python_files(tmp_path: Path):
    files = [SourceFile(Path("app.js"), "javascript", 1)]
    assert analyze_python_symbols(tmp_path, files) == []

from pathlib import Path

from repomind.domain.models import SourceFile
from repomind.infrastructure.python_ast.complexity_analyzer import analyze_python_complexity


def _analyze(tmp_path: Path, source_text: str):
    source = tmp_path / "sample.py"
    source.write_text(source_text, encoding="utf-8")
    files = [SourceFile(Path("sample.py"), "python", len(source_text.splitlines()))]
    return analyze_python_complexity(tmp_path, files)


def test_simple_function_has_complexity_one(tmp_path):
    results = _analyze(tmp_path, "def plain():\n    return 42\n")
    assert [(item.name, item.score) for item in results] == [("plain", 1)]
    assert (results[0].line, results[0].end_line) == (1, 2)


def test_counts_if_for_while_except_and_conditional_expression(tmp_path):
    results = _analyze(
        tmp_path,
        "def decisions(items, flag):\n"
        "    if flag:\n"
        "        for item in items:\n"
        "            while item:\n"
        "                try:\n"
        "                    value = 1 if flag else 0\n"
        "                except ValueError:\n"
        "                    value = 0\n",
    )
    assert results[0].score == 6


def test_counts_boolean_operands_and_additional_match_cases(tmp_path):
    results = _analyze(
        tmp_path,
        "def choose(a, b, c, value):\n"
        "    if a and b and c:\n"
        "        pass\n"
        "    match value:\n"
        "        case 1:\n"
        "            pass\n"
        "        case 2:\n"
        "            pass\n"
        "        case _:\n"
        "            pass\n",
    )
    assert results[0].score == 6


def test_nested_functions_and_methods_are_measured_independently(tmp_path):
    results = _analyze(
        tmp_path,
        "def outer(flag):\n"
        "    if flag:\n"
        "        pass\n"
        "    def inner(value):\n"
        "        if value:\n"
        "            if value > 1:\n"
        "                pass\n"
        "    class Nested:\n"
        "        def method(self, value):\n"
        "            if value:\n"
        "                pass\n",
    )
    assert [(item.name, item.score) for item in results] == [
        ("outer", 2), ("outer.inner", 3), ("outer.Nested.method", 2)
    ]


def test_analyzes_async_functions_and_async_for(tmp_path):
    results = _analyze(
        tmp_path,
        "async def fetch(items):\n"
        "    async for item in items:\n"
        "        if item:\n"
        "            pass\n",
    )
    assert [(item.name, item.score) for item in results] == [("fetch", 3)]


def test_counts_assertions_and_comprehension_branches(tmp_path):
    results = _analyze(
        tmp_path,
        "def build(items):\n"
        "    assert items\n"
        "    listed = [item for item in items if item]\n"
        "    unique = {item for item in items if item}\n"
        "    mapped = {item: item for item in items if item}\n"
        "    generated = (item for item in items if item)\n"
        "    return listed, unique, mapped, generated\n",
    )
    assert [(item.name, item.score) for item in results] == [("build", 10)]


def test_skips_invalid_python_and_non_python_files(tmp_path):
    (tmp_path / "broken.py").write_text("def broken(:\n", encoding="utf-8")
    files = [
        SourceFile(Path("broken.py"), "python", 1),
        SourceFile(Path("app.js"), "javascript", 1),
    ]
    assert analyze_python_complexity(tmp_path, files) == []


def test_skips_unreadable_python_files(tmp_path, monkeypatch):
    source = tmp_path / "unreadable.py"
    source.write_text("def hidden():\n    pass\n", encoding="utf-8")
    files = [SourceFile(Path("unreadable.py"), "python", 2)]

    import tokenize

    def fail_open(*args, **kwargs):
        raise OSError("permission denied")

    monkeypatch.setattr(tokenize, "open", fail_open)
    assert analyze_python_complexity(tmp_path, files) == []


def test_results_are_sorted_by_file_and_source_position(tmp_path):
    (tmp_path / "z.py").write_text("def zebra():\n    pass\n", encoding="utf-8")
    (tmp_path / "a.py").write_text(
        "def second():\n    pass\n\ndef first():\n    pass\n", encoding="utf-8"
    )
    files = [
        SourceFile(Path("z.py"), "python", 2),
        SourceFile(Path("a.py"), "python", 5),
    ]

    results = analyze_python_complexity(tmp_path, files)

    assert [(item.file_path, item.name) for item in results] == [
        ("a.py", "second"), ("a.py", "first"), ("z.py", "zebra")
    ]

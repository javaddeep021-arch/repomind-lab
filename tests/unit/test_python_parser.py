import ast
import tokenize
from pathlib import Path

from repomind.application.use_cases.analyze_repository import analyze_repository
from repomind.infrastructure.filesystem.scanner import scan_repository
from repomind.infrastructure.python_ast.parser import parse_python_modules


def test_analysis_parses_each_python_file_once(tmp_path, monkeypatch):
    (tmp_path / "one.py").write_text("def first():\n    return 1\n", encoding="utf-8")
    (tmp_path / "two.py").write_text("def second():\n    return 2\n", encoding="utf-8")
    import tokenize

    original_parse = ast.parse
    original_open = tokenize.open
    parsed_sources = []
    opened_files = []

    def counted_parse(source, *args, **kwargs):
        parsed_sources.append(source)
        return original_parse(source, *args, **kwargs)

    def counted_open(filename):
        opened_files.append(Path(filename).name)
        return original_open(filename)

    monkeypatch.setattr(ast, "parse", counted_parse)
    monkeypatch.setattr(tokenize, "open", counted_open)
    result = analyze_repository(tmp_path)

    assert len(parsed_sources) == 2
    assert sorted(opened_files) == ["one.py", "two.py"]
    assert [item.name for item in result.symbols] == ["first", "second"]
    assert [item.name for item in result.complexity] == ["first", "second"]


def test_pep263_encoding_cookie_is_respected(tmp_path):
    source = tmp_path / "latin.py"
    source.write_bytes(
        "# -*- coding: latin-1 -*-\ndef café():\n    return 'olé'\n".encode("latin-1")
    )

    result = analyze_repository(tmp_path)

    assert [item.name for item in result.symbols] == ["café"]
    assert not [item for item in result.findings if item.rule_id == "PY001"]


def test_unreadable_python_file_emits_one_py001(tmp_path, monkeypatch):
    source = tmp_path / "unreadable.py"
    source.write_text("pass\n", encoding="utf-8")

    def fail_open(*args, **kwargs):
        raise OSError("permission denied")

    monkeypatch.setattr(tokenize, "open", fail_open)
    result = analyze_repository(tmp_path)

    findings = [item for item in result.findings if item.rule_id == "PY001"]
    assert len(findings) == 1
    assert findings[0].file_path == "unreadable.py"


def test_parser_returns_syntax_error_on_module_without_tree(tmp_path):
    source = tmp_path / "broken.py"
    source.write_text("def broken(:\n", encoding="utf-8")
    modules = parse_python_modules(tmp_path, scan_repository(tmp_path).files)

    assert len(modules) == 1
    assert modules[0].tree is None
    assert [finding.rule_id for finding in modules[0].findings] == ["PY002"]

from pathlib import Path

import pytest

from repomind.analysis.decomposition_rules import check_decomposition_candidates
from repomind.domain.models import FunctionComplexity, SourceFile, Symbol


def test_flags_large_module_with_multiple_complex_top_level_functions():
    files = [SourceFile(Path("src/dependencies.py"), "python", 180)]
    symbols = [
        Symbol("resolve", "function", "src/dependencies.py", 10, 90),
        Symbol("find_cycles", "function", "src/dependencies.py", 95, 140),
        Symbol("Dependency", "class", "src/dependencies.py", 145, 160),
        Symbol("Resolution", "class", "src/dependencies.py", 165, 175),
        Symbol("helper", "function", "src/dependencies.py", 176, 180, parent="Nested"),
    ]
    complexity = [
        FunctionComplexity("resolve", "src/dependencies.py", 10, 90, 24),
        FunctionComplexity("find_cycles", "src/dependencies.py", 95, 140, 18),
        FunctionComplexity("Dependency.method", "src/dependencies.py", 150, 155, 30),
    ]

    findings = check_decomposition_candidates(files, symbols, complexity)

    assert len(findings) == 1
    assert findings[0].rule_id == "MOD001"
    assert findings[0].line == 10
    assert "resolve (line 10, complexity 24)" in findings[0].message
    assert "find_cycles (line 95, complexity 18)" in findings[0].message
    assert "validate cohesion" in findings[0].message


def test_requires_all_signals_and_ignores_test_or_non_python_modules():
    files = [
        SourceFile(Path("src/small.py"), "python", 149),
        SourceFile(Path("tests/large.py"), "python", 300),
        SourceFile(Path("src/large.js"), "javascript", 300),
    ]
    symbols = [
        Symbol(name, "function", path, 1, 2)
        for path in ("src/small.py", "tests/large.py", "src/large.js")
        for name in ("a", "b", "c", "d")
    ]
    complexity = [
        FunctionComplexity(name, path, index, index + 1, 20)
        for path in ("src/small.py", "tests/large.py", "src/large.js")
        for index, name in enumerate(("a", "b"), 1)
    ]
    assert check_decomposition_candidates(files, symbols, complexity) == []


@pytest.mark.parametrize("kwargs", [
    {"min_lines": 0},
    {"min_top_level_symbols": True},
    {"min_complexity": -1},
])
def test_thresholds_must_be_positive_integers(kwargs):
    with pytest.raises(ValueError, match="positive integer"):
        check_decomposition_candidates([], [], [], **kwargs)

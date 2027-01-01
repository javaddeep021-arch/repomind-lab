"""Heuristic recommendations for reviewing module decomposition boundaries."""

from __future__ import annotations

from repomind.analysis.module_metrics import is_test_module
from repomind.domain.models import Finding, FunctionComplexity, SourceFile, Symbol
from repomind.domain.rules import Severity


def _validate_thresholds(min_lines: int, min_top_level_symbols: int, min_complexity: int) -> None:
    for name, value in (
        ("min_lines", min_lines),
        ("min_top_level_symbols", min_top_level_symbols),
        ("min_complexity", min_complexity),
    ):
        if type(value) is not int or value < 1:
            raise ValueError(f"Decomposition {name} must be a positive integer.")


def _index_top_level_symbols(symbols: list[Symbol]) -> dict[str, list[Symbol]]:
    grouped: dict[str, list[Symbol]] = {}
    for symbol in symbols:
        if symbol.parent is None and symbol.kind in {"class", "function"}:
            grouped.setdefault(symbol.file_path, []).append(symbol)
    return grouped


def _index_complex_functions(
    complexity: list[FunctionComplexity], min_complexity: int,
) -> dict[str, list[FunctionComplexity]]:
    grouped: dict[str, list[FunctionComplexity]] = {}
    for item in complexity:
        if item.score >= min_complexity and "." not in item.name:
            grouped.setdefault(item.file_path, []).append(item)
    for items in grouped.values():
        items.sort(key=lambda item: (-item.score, item.line, item.name))
    return grouped


def _candidate_finding(
    source: SourceFile,
    declarations: list[Symbol],
    complex_functions: list[FunctionComplexity],
    min_complexity: int,
) -> Finding:
    boundaries = ", ".join(
        f"{item.name} (line {item.line}, complexity {item.score})"
        for item in complex_functions[:4]
    )
    return Finding(
        rule_id="MOD001",
        message=(
            f"Possible decomposition candidate: {source.line_count} lines, "
            f"{len(declarations)} top-level declarations, and "
            f"{len(complex_functions)} top-level functions with complexity "
            f">= {min_complexity}. Review extraction boundaries around: "
            f"{boundaries}. This is a heuristic; validate cohesion before splitting."
        ),
        file_path=source.path.as_posix(),
        line=complex_functions[0].line,
        severity=Severity.WARNING,
    )


def check_decomposition_candidates(
    files: list[SourceFile],
    symbols: list[Symbol],
    complexity: list[FunctionComplexity],
    *,
    min_lines: int = 150,
    min_top_level_symbols: int = 4,
    min_complexity: int = 15,
) -> list[Finding]:
    """Flag large modules with several declarations and multiple complex functions.

    This is deliberately a conservative review signal, not an assertion that
    declarations are semantically unrelated or should always be split.
    """
    _validate_thresholds(min_lines, min_top_level_symbols, min_complexity)
    symbols_by_file = _index_top_level_symbols(symbols)
    complexity_by_file = _index_complex_functions(complexity, min_complexity)
    findings: list[Finding] = []
    for source in files:
        path = source.path.as_posix()
        if source.language != "python" or is_test_module(path):
            continue
        declarations = symbols_by_file.get(path, [])
        complex_functions = complexity_by_file.get(path, [])
        if (source.line_count >= min_lines
                and len(declarations) >= min_top_level_symbols
                and len(complex_functions) >= 2):
            findings.append(_candidate_finding(
                source, declarations, complex_functions, min_complexity,
            ))
    return findings

from __future__ import annotations

from pathlib import Path

from repomind.analysis.complexity_rules import check_complexity
from repomind.analysis.decomposition_rules import check_decomposition_candidates
from repomind.application.ports import AnalysisServices, ParsedPythonModule
from repomind.domain.config import AnalysisConfig
from repomind.domain.models import AnalysisResult


def analyze_complexity(
    root: Path, result: AnalysisResult, modules: list[ParsedPythonModule],
    config: AnalysisConfig, services: AnalysisServices,
) -> None:
    """Collect function complexity and evaluate complexity-related rules."""
    result.complexity.extend(services.python_analyzer.complexity(root, result.files, modules))
    result.findings.extend(check_decomposition_candidates(
        result.files, result.symbols, result.complexity,
        min_lines=config.decomposition_min_lines,
        min_top_level_symbols=config.decomposition_min_top_level_symbols,
        min_complexity=config.decomposition_min_complexity,
    ))
    result.findings.extend(check_complexity(
        result.complexity,
        warning_threshold=config.complexity_warning_threshold,
        error_threshold=config.complexity_error_threshold,
    ))

from __future__ import annotations

from pathlib import Path

from repomind.application.ports import AnalysisServices
from repomind.application.use_cases.stages.complexity import analyze_complexity
from repomind.application.use_cases.stages.dependencies import analyze_dependencies
from repomind.application.use_cases.stages.source import extract_python_data
from repomind.application.use_cases.stages.structure import analyze_module_structure
from repomind.domain.config import AnalysisConfig
from repomind.domain.models import AnalysisResult


def run_analysis(
    root: str | Path, config: AnalysisConfig, services: AnalysisServices,
) -> AnalysisResult:
    """Coordinate focused analysis stages through application ports."""
    resolved_root = Path(root).expanduser().resolve()
    result = services.scanner.scan(resolved_root, config)
    modules = extract_python_data(resolved_root, result, services)
    dependencies = analyze_dependencies(result, config)
    analyze_module_structure(resolved_root, result, modules, dependencies, config, services)
    analyze_complexity(resolved_root, result, modules, config, services)
    return result

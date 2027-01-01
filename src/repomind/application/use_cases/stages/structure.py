from __future__ import annotations

from pathlib import Path

from repomind.analysis.coupling_rules import check_coupling_hotspots
from repomind.analysis.module_metrics import calculate_module_metrics
from repomind.application.ports import AnalysisServices, ParsedPythonModule
from repomind.domain.config import AnalysisConfig
from repomind.domain.models import AnalysisResult, Dependency


def analyze_module_structure(
    root: Path, result: AnalysisResult, modules: list[ParsedPythonModule],
    dependencies: list[Dependency], config: AnalysisConfig, services: AnalysisServices,
) -> None:
    """Collect symbols and module coupling metrics from parsed source."""
    result.symbols.extend(services.python_analyzer.symbols(root, result.files, modules))
    result.module_metrics.extend(calculate_module_metrics(result.files, dependencies))
    result.findings.extend(check_coupling_hotspots(
        result.module_metrics, warning_threshold=config.coupling_warning_threshold,
    ))

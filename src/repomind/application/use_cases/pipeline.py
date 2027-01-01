from __future__ import annotations

from pathlib import Path

from repomind.analysis.architecture_rules import check_architecture_rules
from repomind.analysis.complexity_rules import check_complexity
from repomind.analysis.coupling_rules import check_coupling_hotspots
from repomind.analysis.cycle_detection import find_circular_dependencies
from repomind.analysis.dependency_resolver import resolve_python_dependencies
from repomind.analysis.decomposition_rules import check_decomposition_candidates
from repomind.analysis.module_metrics import calculate_module_metrics
from repomind.analysis.graph_components import check_highly_connected_components
from repomind.analysis.size_rules import check_oversized_modules
from repomind.application.ports import AnalysisServices
from repomind.domain.config import AnalysisConfig
from repomind.domain.models import AnalysisResult


def run_analysis(
    root: str | Path, config: AnalysisConfig, services: AnalysisServices,
) -> AnalysisResult:
    """Coordinate analysis through application ports, without concrete adapters."""
    resolved_root = Path(root).expanduser().resolve()
    result = services.scanner.scan(resolved_root, config)
    modules = services.python_analyzer.parse(resolved_root, result.files)
    imports, parser_findings = services.python_analyzer.imports(resolved_root, result.files, modules)
    resolution = resolve_python_dependencies(result.files, imports)
    internal = resolution.dependencies

    result.imports.extend(imports)
    result.dependencies.extend(internal)
    result.unresolved_imports.extend(resolution.unresolved_imports)
    result.findings.extend(parser_findings)
    result.findings.extend(check_oversized_modules(
        result.files, warning_threshold_lines=config.size_warning_threshold_lines,
    ))
    result.findings.extend(resolution.findings)
    result.findings.extend(find_circular_dependencies(internal))
    result.findings.extend(check_highly_connected_components(
        result.files, internal,
        min_component_size=config.graph_min_component_size,
        min_density=config.graph_min_density,
    ))
    layers = list(config.architecture_layers) if config.architecture_layers is not None else None
    result.findings.extend(check_architecture_rules(internal, layers))
    result.symbols.extend(services.python_analyzer.symbols(resolved_root, result.files, modules))
    result.module_metrics.extend(calculate_module_metrics(result.files, internal))
    result.findings.extend(check_coupling_hotspots(
        result.module_metrics, warning_threshold=config.coupling_warning_threshold,
    ))
    result.complexity.extend(services.python_analyzer.complexity(resolved_root, result.files, modules))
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
    return result

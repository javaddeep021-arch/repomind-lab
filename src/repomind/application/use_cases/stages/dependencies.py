from __future__ import annotations

from repomind.analysis.architecture_rules import check_architecture_rules
from repomind.analysis.cycle_detection import find_circular_dependencies
from repomind.analysis.dependency_resolver import resolve_python_dependencies
from repomind.analysis.graph_components import check_highly_connected_components
from repomind.analysis.size_rules import check_oversized_modules
from repomind.domain.config import AnalysisConfig
from repomind.domain.models import AnalysisResult, Dependency


def analyze_dependencies(result: AnalysisResult, config: AnalysisConfig) -> list[Dependency]:
    """Resolve imports and evaluate repository dependency-graph rules."""
    resolution = resolve_python_dependencies(result.files, result.imports)
    internal = resolution.dependencies
    result.dependencies.extend(internal)
    result.unresolved_imports.extend(resolution.unresolved_imports)
    result.findings.extend(resolution.findings)
    result.findings.extend(check_oversized_modules(
        result.files, warning_threshold_lines=config.size_warning_threshold_lines,
    ))
    result.findings.extend(find_circular_dependencies(internal))
    result.findings.extend(check_highly_connected_components(
        result.files, internal,
        min_component_size=config.graph_min_component_size,
        min_density=config.graph_min_density,
    ))
    layers = list(config.architecture_layers) if config.architecture_layers is not None else None
    result.findings.extend(check_architecture_rules(internal, layers))
    return internal

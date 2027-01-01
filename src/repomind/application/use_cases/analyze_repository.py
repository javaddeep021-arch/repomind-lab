from pathlib import Path

from repomind.analysis.architecture_rules import check_architecture_rules, load_architecture_layers
from repomind.analysis.complexity_rules import check_complexity
from repomind.analysis.dependencies import (
    find_circular_dependencies,
    resolve_internal_dependencies,
)
from repomind.analysis.module_metrics import calculate_module_metrics
from repomind.domain.models import AnalysisResult
from repomind.infrastructure.filesystem.scanner import scan_repository
from repomind.infrastructure.python_ast.complexity_analyzer import analyze_python_complexity
from repomind.infrastructure.python_ast.import_analyzer import analyze_python_imports
from repomind.infrastructure.python_ast.symbol_analyzer import analyze_python_symbols


def analyze_repository(root: str | Path) -> AnalysisResult:
    """Run read-only source discovery and safe Python AST analysis."""
    resolved_root = Path(root).expanduser().resolve()
    result = scan_repository(resolved_root)
    dependencies, findings = analyze_python_imports(resolved_root, result.files)
    internal = resolve_internal_dependencies(result.files, dependencies)
    result.dependencies.extend(dependencies)
    result.dependencies.extend(internal)
    result.findings.extend(findings)
    result.findings.extend(find_circular_dependencies(internal))
    result.findings.extend(check_architecture_rules(internal, load_architecture_layers(resolved_root)))
    result.symbols.extend(analyze_python_symbols(resolved_root, result.files))
    result.module_metrics.extend(calculate_module_metrics(result.files, internal))
    result.complexity.extend(analyze_python_complexity(resolved_root, result.files))
    result.findings.extend(check_complexity(result.complexity))
    return result

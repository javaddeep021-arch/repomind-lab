from pathlib import Path

from repomind.analysis.architecture_rules import check_architecture_rules
from repomind.analysis.complexity_rules import check_complexity
from repomind.analysis.dependencies import (
    find_circular_dependencies,
    resolve_internal_dependencies,
)
from repomind.analysis.module_metrics import calculate_module_metrics
from repomind.domain.config import AnalysisConfig
from repomind.domain.models import AnalysisResult
from repomind.infrastructure.filesystem.scanner import scan_repository
from repomind.infrastructure.python_ast.complexity_analyzer import analyze_python_complexity
from repomind.infrastructure.python_ast.import_analyzer import analyze_python_imports
from repomind.infrastructure.python_ast.parser import parse_python_modules
from repomind.infrastructure.python_ast.symbol_analyzer import analyze_python_symbols


def analyze_repository(root: str | Path, config: AnalysisConfig | None = None) -> AnalysisResult:
    """Run read-only source discovery and safe Python AST analysis."""
    resolved_root = Path(root).expanduser().resolve()
    if config is None and (resolved_root / "repomind.json").is_file():
        options = AnalysisConfig.from_file(resolved_root / "repomind.json")
    else:
        options = config or AnalysisConfig()
    result = scan_repository(
        resolved_root,
        excluded_dirs=set(options.excluded_dirs),
        include_patterns=options.include_patterns,
        exclude_patterns=options.exclude_patterns,
        max_source_file_bytes=options.max_source_file_bytes,
    )
    parsed_modules = parse_python_modules(resolved_root, result.files)
    dependencies, findings = analyze_python_imports(resolved_root, result.files, parsed_modules)
    internal = resolve_internal_dependencies(result.files, dependencies)
    result.dependencies.extend(dependencies)
    result.dependencies.extend(internal)
    result.findings.extend(findings)
    result.findings.extend(find_circular_dependencies(internal))
    layers = list(options.architecture_layers) if options.architecture_layers is not None else None
    result.findings.extend(check_architecture_rules(internal, layers))
    result.symbols.extend(analyze_python_symbols(resolved_root, result.files, parsed_modules))
    result.module_metrics.extend(calculate_module_metrics(result.files, internal))
    result.complexity.extend(analyze_python_complexity(resolved_root, result.files, parsed_modules))
    result.findings.extend(check_complexity(
        result.complexity,
        warning_threshold=options.complexity_warning_threshold,
        error_threshold=options.complexity_error_threshold,
    ))
    return result

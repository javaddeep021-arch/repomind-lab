from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from repomind.analysis.health import calculate_health_score, health_label
from repomind.domain.models import (
    AnalysisResult, Dependency, Finding, FunctionComplexity, ModuleMetrics, Symbol,
)


@dataclass(frozen=True)
class ReportContext:
    """Shared, deterministically ordered data for every report renderer."""

    root: Path
    languages: tuple[tuple[str, int], ...]
    total_lines: int
    raw_imports: tuple[Dependency, ...]
    internal_dependencies: tuple[Dependency, ...]
    findings: tuple[Finding, ...]
    symbols: tuple[Symbol, ...]
    module_metrics: tuple[ModuleMetrics, ...]
    complexity: tuple[FunctionComplexity, ...]
    health_score: int
    health_label: str


def build_report_context(result: AnalysisResult, root: str | Path) -> ReportContext:
    """Compute shared summaries and stable ordering once per analysis run."""
    languages = Counter(item.language for item in result.files)
    raw_imports = tuple(sorted(
        (item for item in result.dependencies if item.kind != "internal-python-import"),
        key=lambda item: (item.source, item.target, item.kind),
    ))
    internal = tuple(sorted(
        (item for item in result.dependencies if item.kind == "internal-python-import"),
        key=lambda item: (item.source, item.target),
    ))
    findings = tuple(sorted(
        result.findings, key=lambda item: (item.file_path, item.line or 0, item.rule_id)
    ))
    symbols = tuple(sorted(
        result.symbols, key=lambda item: (item.file_path, item.line, item.kind, item.name)
    ))
    metrics = tuple(sorted(result.module_metrics, key=lambda item: item.file_path))
    complexity = tuple(sorted(
        result.complexity, key=lambda item: (item.file_path, item.line, item.name)
    ))
    score = calculate_health_score(result)
    return ReportContext(
        root=Path(root).expanduser().resolve(),
        languages=tuple(sorted(languages.items())),
        total_lines=sum(item.line_count for item in result.files),
        raw_imports=raw_imports,
        internal_dependencies=internal,
        findings=findings,
        symbols=symbols,
        module_metrics=metrics,
        complexity=complexity,
        health_score=score,
        health_label=health_label(score),
    )

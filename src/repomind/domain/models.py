from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from repomind.domain.rules import Severity

ANALYSIS_SCHEMA_VERSION = 1


@dataclass(frozen=True)
class SourceFile:
    path: Path
    language: str
    line_count: int
    source_text: str | None = field(default=None, repr=False, compare=False)


@dataclass(frozen=True)
class Dependency:
    source: str
    target: str
    kind: str = "import"


@dataclass(frozen=True)
class Symbol:
    name: str
    kind: str
    file_path: str
    line: int
    end_line: int
    parent: str | None = None


@dataclass(frozen=True)
class FunctionComplexity:
    name: str
    file_path: str
    line: int
    end_line: int
    score: int

    @property
    def level(self) -> str:
        if self.score <= 5:
            return "low"
        if self.score <= 10:
            return "moderate"
        if self.score <= 20:
            return "high"
        return "very high"


@dataclass(frozen=True)
class ModuleMetrics:
    file_path: str
    fan_in: int
    fan_out: int

    @property
    def coupling_score(self) -> int:
        """Combined unique incoming and outgoing dependency count."""
        return self.fan_in + self.fan_out


@dataclass(frozen=True)
class Finding:
    rule_id: str
    message: str
    file_path: str
    line: int | None = None
    severity: Severity = Severity.INFO

    def __post_init__(self) -> None:
        try:
            normalized = Severity(self.severity)
        except ValueError as error:
            raise ValueError(f"Unsupported finding severity: {self.severity!r}") from error
        object.__setattr__(self, "severity", normalized)


@dataclass
class AnalysisResult:
    files: list[SourceFile] = field(default_factory=list)
    imports: list[Dependency] = field(default_factory=list)
    dependencies: list[Dependency] = field(default_factory=list)
    unresolved_imports: list[Dependency] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)
    symbols: list[Symbol] = field(default_factory=list)
    module_metrics: list[ModuleMetrics] = field(default_factory=list)
    complexity: list[FunctionComplexity] = field(default_factory=list)

    @property
    def raw_imports(self) -> list[Dependency]:
        """Compatibility alias for imports extracted before internal resolution."""
        return self.imports

    def to_dict(self) -> dict[str, Any]:
        """Serialize the analysis result using the stable version-1 JSON contract."""
        return {
            "schema_version": ANALYSIS_SCHEMA_VERSION,
            "files": [
                {"path": item.path.as_posix(), "language": item.language, "line_count": item.line_count}
                for item in sorted(self.files, key=lambda value: value.path.as_posix())
            ],
            "imports": [
                {"source": item.source, "target": item.target, "kind": item.kind}
                for item in sorted(self.imports, key=lambda value: (value.source, value.target, value.kind))
            ],
            "dependencies": [
                {"source": item.source, "target": item.target, "kind": item.kind}
                for item in sorted(self.dependencies, key=lambda value: (value.source, value.target, value.kind))
            ],
            "unresolved_imports": [
                {"source": item.source, "target": item.target, "kind": item.kind}
                for item in sorted(self.unresolved_imports, key=lambda value: (value.source, value.target, value.kind))
            ],
            "symbols": [
                {"name": item.name, "kind": item.kind, "file_path": item.file_path,
                 "line": item.line, "end_line": item.end_line, "parent": item.parent}
                for item in sorted(self.symbols, key=lambda value: (value.file_path, value.line, value.kind, value.name))
            ],
            "module_metrics": [
                {"file_path": item.file_path, "fan_in": item.fan_in, "fan_out": item.fan_out,
                 "coupling_score": item.coupling_score}
                for item in sorted(self.module_metrics, key=lambda value: value.file_path)
            ],
            "complexity": [
                {"name": item.name, "file_path": item.file_path, "line": item.line,
                 "end_line": item.end_line, "score": item.score, "level": item.level}
                for item in sorted(self.complexity, key=lambda value: (value.file_path, value.line, value.name))
            ],
            "findings": [
                {"rule_id": item.rule_id, "message": item.message, "file_path": item.file_path,
                 "line": item.line, "severity": item.severity.value}
                for item in sorted(self.findings, key=lambda value: (value.file_path, value.line or 0, value.rule_id))
            ],
        }

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class SourceFile:
    path: Path
    language: str
    line_count: int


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


@dataclass(frozen=True)
class ModuleMetrics:
    file_path: str
    fan_in: int
    fan_out: int


@dataclass(frozen=True)
class Finding:
    rule_id: str
    message: str
    file_path: str
    line: int | None = None
    severity: str = "info"


@dataclass
class AnalysisResult:
    files: list[SourceFile] = field(default_factory=list)
    dependencies: list[Dependency] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)
    symbols: list[Symbol] = field(default_factory=list)
    module_metrics: list[ModuleMetrics] = field(default_factory=list)
    complexity: list[FunctionComplexity] = field(default_factory=list)

from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from repomind.domain.config import AnalysisConfig
from repomind.domain.models import (
    AnalysisResult, Dependency, Finding, FunctionComplexity, SourceFile, Symbol,
)


@dataclass(frozen=True)
class ParsedPythonModule:
    """Application-level contract for one decoded Python module."""

    path: str
    text: str | None
    tree: ast.Module | None
    findings: tuple[Finding, ...] = ()


class RepositoryScanner(Protocol):
    def scan(self, root: Path, config: AnalysisConfig) -> AnalysisResult: ...


class PythonAnalyzer(Protocol):
    def parse(self, root: Path, files: list[SourceFile]) -> list[ParsedPythonModule]: ...

    def imports(
        self, root: Path, files: list[SourceFile], modules: list[ParsedPythonModule]
    ) -> tuple[list[Dependency], list[Finding]]: ...

    def symbols(
        self, root: Path, files: list[SourceFile], modules: list[ParsedPythonModule]
    ) -> list[Symbol]: ...

    def complexity(
        self, root: Path, files: list[SourceFile], modules: list[ParsedPythonModule]
    ) -> list[FunctionComplexity]: ...


@dataclass(frozen=True)
class AnalysisServices:
    scanner: RepositoryScanner
    python_analyzer: PythonAnalyzer

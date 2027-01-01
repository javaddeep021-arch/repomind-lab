from pathlib import Path

from repomind.application.ports import ParsedPythonModule
from repomind.domain.models import Dependency, Finding, FunctionComplexity, SourceFile, Symbol
from repomind.infrastructure.python_ast.complexity_analyzer import analyze_python_complexity
from repomind.infrastructure.python_ast.import_analyzer import analyze_python_imports
from repomind.infrastructure.python_ast.parser import parse_python_modules
from repomind.infrastructure.python_ast.symbol_analyzer import analyze_python_symbols


class StandardLibraryPythonAnalyzer:
    """Default AST adapter implementing the application PythonAnalyzer port."""

    def parse(self, root: Path, files: list[SourceFile]) -> list[ParsedPythonModule]:
        return parse_python_modules(root, files)

    def imports(
        self, root: Path, files: list[SourceFile], modules: list[ParsedPythonModule]
    ) -> tuple[list[Dependency], list[Finding]]:
        return analyze_python_imports(root, files, modules)

    def symbols(
        self, root: Path, files: list[SourceFile], modules: list[ParsedPythonModule]
    ) -> list[Symbol]:
        return analyze_python_symbols(root, files, modules)

    def complexity(
        self, root: Path, files: list[SourceFile], modules: list[ParsedPythonModule]
    ) -> list[FunctionComplexity]:
        return analyze_python_complexity(root, files, modules)

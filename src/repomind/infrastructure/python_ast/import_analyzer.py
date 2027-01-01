import ast
from pathlib import Path

from repomind.domain.models import Dependency, Finding, SourceFile
from repomind.application.ports import ParsedPythonModule
from repomind.infrastructure.python_ast.parser import parse_python_modules


def analyze_python_imports(
    root: Path, files: list[SourceFile],
    modules: list[ParsedPythonModule] | None = None,
) -> tuple[list[Dependency], list[Finding]]:
    """Extract imports from parsed modules without importing project code."""
    dependencies: list[Dependency] = []
    parsed = modules if modules is not None else parse_python_modules(root, files)
    findings = [finding for module in parsed for finding in module.findings]

    for module in parsed:
        if module.tree is None:
            continue
        for node in ast.walk(module.tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    dependencies.append(Dependency(module.path, alias.name, "python-import"))
            elif isinstance(node, ast.ImportFrom):
                name = node.module or ""
                if node.level:
                    name = "." * node.level + name
                if name:
                    dependencies.append(Dependency(module.path, name, "python-import-from"))

    return dependencies, findings

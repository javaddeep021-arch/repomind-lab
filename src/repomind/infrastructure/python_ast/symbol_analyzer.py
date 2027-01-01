from __future__ import annotations

import ast
from pathlib import Path

from repomind.domain.models import SourceFile, Symbol
from repomind.application.ports import ParsedPythonModule
from repomind.infrastructure.python_ast.parser import parse_python_modules


class _SymbolVisitor(ast.NodeVisitor):
    def __init__(self, file_path: str) -> None:
        self.file_path = file_path
        self.symbols: list[Symbol] = []
        self.parents: list[str] = []

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self._record(node, "class")
        self.parents.append(node.name)
        self.generic_visit(node)
        self.parents.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._visit_function(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._visit_function(node)

    def _visit_function(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        self._record(node, "method" if self.parents else "function")
        self.parents.append(node.name)
        self.generic_visit(node)
        self.parents.pop()

    def _record(self, node: ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef, kind: str) -> None:
        self.symbols.append(Symbol(
            name=node.name,
            kind=kind,
            file_path=self.file_path,
            line=node.lineno,
            end_line=getattr(node, "end_lineno", node.lineno),
            parent=".".join(self.parents) or None,
        ))


def analyze_python_symbols(
    root: Path, files: list[SourceFile],
    modules: list[ParsedPythonModule] | None = None,
) -> list[Symbol]:
    """Extract classes and sync/async functions from parsed Python modules."""
    symbols: list[Symbol] = []
    parsed = modules if modules is not None else parse_python_modules(root, files)
    for module in parsed:
        if module.tree is None:
            continue
        visitor = _SymbolVisitor(module.path)
        visitor.visit(module.tree)
        symbols.extend(visitor.symbols)
    return sorted(symbols, key=lambda item: (item.file_path, item.line, item.kind, item.name))

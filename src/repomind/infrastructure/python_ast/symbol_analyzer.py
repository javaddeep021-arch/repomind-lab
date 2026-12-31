from __future__ import annotations

import ast
from pathlib import Path

from repomind.domain.models import SourceFile, Symbol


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


def analyze_python_symbols(root: Path, files: list[SourceFile]) -> list[Symbol]:
    """Extract classes and sync/async functions using AST without executing code."""
    symbols: list[Symbol] = []
    for source in files:
        if source.language != "python":
            continue
        try:
            text = (root / source.path).read_text(encoding="utf-8")
            tree = ast.parse(text, filename=str(source.path))
        except (OSError, UnicodeError, SyntaxError):
            continue
        visitor = _SymbolVisitor(source.path.as_posix())
        visitor.visit(tree)
        symbols.extend(visitor.symbols)
    return sorted(symbols, key=lambda item: (item.file_path, item.line, item.kind, item.name))

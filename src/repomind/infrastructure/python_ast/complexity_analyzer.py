from __future__ import annotations

import ast
from pathlib import Path

from repomind.domain.models import FunctionComplexity, SourceFile
from repomind.application.ports import ParsedPythonModule
from repomind.infrastructure.python_ast.parser import parse_python_modules


class _DecisionCounter(ast.NodeVisitor):
    def __init__(self) -> None:
        self.score = 1

    def visit_If(self, node: ast.If) -> None:
        self.score += 1
        self.generic_visit(node)

    def visit_For(self, node: ast.For) -> None:
        self.score += 1
        self.generic_visit(node)

    def visit_AsyncFor(self, node: ast.AsyncFor) -> None:
        self.score += 1
        self.generic_visit(node)

    def visit_While(self, node: ast.While) -> None:
        self.score += 1
        self.generic_visit(node)

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        self.score += 1
        self.generic_visit(node)

    def visit_IfExp(self, node: ast.IfExp) -> None:
        self.score += 1
        self.generic_visit(node)

    def visit_BoolOp(self, node: ast.BoolOp) -> None:
        self.score += max(0, len(node.values) - 1)
        self.generic_visit(node)

    def visit_Match(self, node: ast.Match) -> None:
        self.score += max(0, len(node.cases) - 1)
        self.generic_visit(node)

    def visit_Assert(self, node: ast.Assert) -> None:
        self.score += 1
        self.generic_visit(node)

    def _visit_comprehension(self, node: ast.AST) -> None:
        generators = getattr(node, "generators", ())
        self.score += len(generators)
        self.score += sum(len(generator.ifs) for generator in generators)
        self.generic_visit(node)

    def visit_ListComp(self, node: ast.ListComp) -> None:
        self._visit_comprehension(node)

    def visit_SetComp(self, node: ast.SetComp) -> None:
        self._visit_comprehension(node)

    def visit_DictComp(self, node: ast.DictComp) -> None:
        self._visit_comprehension(node)

    def visit_GeneratorExp(self, node: ast.GeneratorExp) -> None:
        self._visit_comprehension(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        return

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        return

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        return


class _ComplexityVisitor(ast.NodeVisitor):
    def __init__(self, file_path: str) -> None:
        self.file_path = file_path
        self.results: list[FunctionComplexity] = []
        self.scope: list[str] = []

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self.scope.append(node.name)
        self.generic_visit(node)
        self.scope.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._visit_function(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._visit_function(node)

    def _visit_function(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        counter = _DecisionCounter()
        for statement in node.body:
            counter.visit(statement)
        self.results.append(FunctionComplexity(
            name=".".join([*self.scope, node.name]),
            file_path=self.file_path,
            line=node.lineno,
            end_line=getattr(node, "end_lineno", node.lineno),
            score=counter.score,
        ))
        self.scope.append(node.name)
        self.generic_visit(node)
        self.scope.pop()


def analyze_python_complexity(
    root: Path, files: list[SourceFile],
    modules: list[ParsedPythonModule] | None = None,
) -> list[FunctionComplexity]:
    """Measure cyclomatic complexity from parsed Python modules."""
    results: list[FunctionComplexity] = []
    parsed = modules if modules is not None else parse_python_modules(root, files)
    for module in parsed:
        if module.tree is None:
            continue
        visitor = _ComplexityVisitor(module.path)
        visitor.visit(module.tree)
        results.extend(visitor.results)
    return sorted(results, key=lambda item: (item.file_path, item.line, item.name))

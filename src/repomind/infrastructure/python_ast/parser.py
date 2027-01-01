from __future__ import annotations

import ast
import tokenize
from dataclasses import dataclass
from pathlib import Path

from repomind.domain.models import Finding, SourceFile


@dataclass(frozen=True)
class ParsedPythonModule:
    """One decoded and parsed Python source module plus any ingestion finding."""

    path: str
    text: str | None
    tree: ast.Module | None
    findings: tuple[Finding, ...] = ()


def parse_python_modules(root: Path, files: list[SourceFile]) -> list[ParsedPythonModule]:
    """Decode and parse each discovered Python source file exactly once."""
    modules: list[ParsedPythonModule] = []
    for source in files:
        if source.language != "python":
            continue
        relative_path = source.path.as_posix()
        try:
            text = source.source_text
            if text is None:
                with tokenize.open(root / source.path) as stream:
                    text = stream.read()
        except (OSError, UnicodeError, SyntaxError) as error:
            finding = Finding(
                "PY001", f"Could not read Python source file: {error}", relative_path
            )
            modules.append(ParsedPythonModule(relative_path, None, None, (finding,)))
            continue

        try:
            tree = ast.parse(text, filename=relative_path)
        except SyntaxError as error:
            finding = Finding(
                "PY002", f"Python syntax error: {error.msg}", relative_path,
                error.lineno, "warning",
            )
            modules.append(ParsedPythonModule(relative_path, text, None, (finding,)))
            continue
        modules.append(ParsedPythonModule(relative_path, text, tree))
    return modules

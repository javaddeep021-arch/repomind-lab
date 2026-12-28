import ast
from pathlib import Path

from repomind.domain.models import Dependency, Finding, SourceFile


def analyze_python_imports(root: Path, files: list[SourceFile]) -> tuple[list[Dependency], list[Finding]]:
    """Extract Python imports without importing or executing project code."""
    dependencies: list[Dependency] = []
    findings: list[Finding] = []

    for source in files:
        if source.language != "python":
            continue
        path = root / source.path
        try:
            text = path.read_text(encoding="utf-8")
            tree = ast.parse(text, filename=str(source.path))
        except (OSError, UnicodeError):
            findings.append(Finding("PY001", "Could not read Python source file.", source.path.as_posix()))
            continue
        except SyntaxError as error:
            findings.append(Finding("PY002", f"Python syntax error: {error.msg}", source.path.as_posix(), error.lineno, "warning"))
            continue

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    dependencies.append(Dependency(source.path.as_posix(), alias.name, "python-import"))
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                if node.level:
                    module = "." * node.level + module
                if module:
                    dependencies.append(Dependency(source.path.as_posix(), module, "python-import-from"))

    return dependencies, findings

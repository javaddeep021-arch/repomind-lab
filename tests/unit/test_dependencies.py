from pathlib import Path

from repomind.analysis.dependencies import (
    find_circular_dependencies,
    resolve_internal_dependencies,
)
from repomind.domain.models import Dependency, SourceFile


def test_resolves_absolute_internal_imports():
    files = [
        SourceFile(Path("pkg/__init__.py"), "python", 1),
        SourceFile(Path("pkg/core.py"), "python", 3),
        SourceFile(Path("app.py"), "python", 2),
    ]
    imports = [Dependency("app.py", "pkg.core", "python-import")]
    resolved = resolve_internal_dependencies(files, imports)
    assert [(item.source, item.target) for item in resolved] == [
        ("app.py", "pkg/core.py")
    ]


def test_resolves_relative_imports_from_package_module():
    files = [
        SourceFile(Path("pkg/__init__.py"), "python", 1),
        SourceFile(Path("pkg/core.py"), "python", 3),
        SourceFile(Path("pkg/service.py"), "python", 2),
    ]
    imports = [Dependency("pkg/service.py", ".core", "python-import-from")]
    resolved = resolve_internal_dependencies(files, imports)
    assert len(resolved) == 1
    assert resolved[0].target == "pkg/core.py"


def test_detects_circular_dependency():
    edges = [
        Dependency("a.py", "b.py", "internal-python-import"),
        Dependency("b.py", "a.py", "internal-python-import"),
    ]
    findings = find_circular_dependencies(edges)
    assert len(findings) == 1
    assert findings[0].rule_id == "ARCH001"
    assert findings[0].severity == "warning"


def test_ignores_acyclic_dependency_graph():
    edges = [
        Dependency("app.py", "core.py", "internal-python-import"),
        Dependency("core.py", "utils.py", "internal-python-import"),
    ]
    assert find_circular_dependencies(edges) == []


def test_detects_large_cycle_without_recursion():
    size = 1500
    edges = [
        Dependency(f"module_{i}.py", f"module_{i + 1}.py",
                   "internal-python-import")
        for i in range(size - 1)
    ]
    edges.append(
        Dependency(f"module_{size - 1}.py", "module_0.py",
                   "internal-python-import")
    )

    findings = find_circular_dependencies(edges)

    assert len(findings) == 1
    assert findings[0].rule_id == "ARCH001"

from pathlib import Path

from repomind.analysis.cycle_detection import find_circular_dependencies
from repomind.analysis.dependency_resolver import resolve_internal_dependencies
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
    assert findings[0].rule_id == "CYC001"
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
    assert findings[0].rule_id == "CYC001"


def test_src_is_removed_only_when_it_is_a_real_source_root():
    files = [
        SourceFile(Path("src.py"), "python", 1),
        SourceFile(Path("app.py"), "python", 1),
    ]
    imports = [Dependency("app.py", "src", "python-import")]
    resolved = resolve_internal_dependencies(files, imports)
    assert [(item.source, item.target) for item in resolved] == [("app.py", "src.py")]


def test_resolves_namespace_package_imports():
    from repomind.analysis.dependency_resolver import resolve_python_dependencies

    files = [
        SourceFile(Path("app.py"), "python", 1),
        SourceFile(Path("pkg/sub/module.py"), "python", 1),
    ]
    resolution = resolve_python_dependencies(
        files, [Dependency("app.py", "pkg", "python-import")]
    )
    assert [(item.source, item.target) for item in resolution.dependencies] == [
        ("app.py", "pkg/sub/module.py")
    ]
    assert resolution.unresolved_imports == []


def test_reports_duplicate_module_names_and_does_not_pick_one_silently():
    from repomind.analysis.dependency_resolver import resolve_python_dependencies

    files = [
        SourceFile(Path("src/pkg/mod.py"), "python", 1),
        SourceFile(Path("pkg/mod.py"), "python", 1),
        SourceFile(Path("app.py"), "python", 1),
    ]
    resolution = resolve_python_dependencies(
        files, [Dependency("app.py", "pkg.mod", "python-import")]
    )
    assert resolution.dependencies == []
    assert len(resolution.unresolved_imports) == 1
    assert any(item.rule_id == "DEP002" for item in resolution.findings)


def test_reports_unresolved_local_import_but_ignores_external_import():
    from repomind.analysis.dependency_resolver import resolve_python_dependencies

    files = [
        SourceFile(Path("pkg/__init__.py"), "python", 1),
        SourceFile(Path("app.py"), "python", 1),
    ]
    resolution = resolve_python_dependencies(files, [
        Dependency("app.py", "pkg.missing", "python-import"),
        Dependency("app.py", "json", "python-import"),
    ])
    assert resolution.dependencies == []
    assert [item.target for item in resolution.unresolved_imports] == ["pkg.missing"]
    assert [item.rule_id for item in resolution.findings] == ["DEP003"]


def test_rejects_relative_import_that_ascends_beyond_package_root():
    from repomind.analysis.dependency_resolver import resolve_python_dependencies

    files = [
        SourceFile(Path("pkg/__init__.py"), "python", 1),
        SourceFile(Path("pkg/module.py"), "python", 1),
    ]
    resolution = resolve_python_dependencies(
        files, [Dependency("pkg/module.py", "..core", "python-import-from")]
    )
    assert resolution.dependencies == []
    assert len(resolution.unresolved_imports) == 1


def test_legacy_dependencies_module_reexports_public_api():
    from repomind.analysis.dependencies import (
        DependencyResolution as LegacyDependencyResolution,
        find_circular_dependencies as legacy_cycle_detector,
        resolve_internal_dependencies as legacy_resolver,
        resolve_python_dependencies as legacy_full_resolver,
    )
    from repomind.analysis.cycle_detection import find_circular_dependencies
    from repomind.analysis.dependency_resolver import (
        DependencyResolution,
        resolve_internal_dependencies,
        resolve_python_dependencies,
    )

    assert LegacyDependencyResolution is DependencyResolution
    assert legacy_cycle_detector is find_circular_dependencies
    assert legacy_resolver is resolve_internal_dependencies
    assert legacy_full_resolver is resolve_python_dependencies


def test_resolves_relative_import_that_ascends_one_package_level():
    files = [
        SourceFile(Path("pkg/__init__.py"), "python", 1),
        SourceFile(Path("pkg/core.py"), "python", 1),
        SourceFile(Path("pkg/sub/__init__.py"), "python", 1),
        SourceFile(Path("pkg/sub/service.py"), "python", 1),
    ]
    imports = [
        Dependency("pkg/sub/service.py", "..core", "python-import-from")
    ]

    resolved = resolve_internal_dependencies(files, imports)

    assert [(item.source, item.target) for item in resolved] == [
        ("pkg/sub/service.py", "pkg/core.py")
    ]


def test_ignores_non_python_dependency_kinds():
    from repomind.analysis.dependency_resolver import resolve_python_dependencies

    files = [SourceFile(Path("pkg/core.py"), "python", 1)]
    imports = [
        Dependency("app.js", "pkg.core", "javascript-import"),
        Dependency("app.py", "pkg.core", "python-import"),
    ]

    resolution = resolve_python_dependencies(files, imports)

    assert [(item.source, item.target) for item in resolution.dependencies] == [
        ("app.py", "pkg/core.py")
    ]


def test_duplicate_unresolved_imports_keep_edges_but_deduplicate_findings():
    from repomind.analysis.dependency_resolver import resolve_python_dependencies

    files = [
        SourceFile(Path("pkg/__init__.py"), "python", 1),
        SourceFile(Path("app.py"), "python", 1),
    ]
    missing = Dependency("app.py", "pkg.missing", "python-import")

    resolution = resolve_python_dependencies(files, [missing, missing])

    assert resolution.dependencies == []
    assert len(resolution.unresolved_imports) == 2
    assert [item.rule_id for item in resolution.findings] == ["DEP003"]


def test_root_package_initializer_does_not_create_empty_module_name():
    from repomind.analysis.dependency_resolver import resolve_python_dependencies

    resolution = resolve_python_dependencies(
        [SourceFile(Path("__init__.py"), "python", 1)],
        [Dependency("app.py", "external", "python-import")],
    )

    assert resolution.dependencies == []
    assert resolution.findings == []
    assert resolution.unresolved_imports == []

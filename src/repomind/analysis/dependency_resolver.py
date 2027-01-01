from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from repomind.domain.models import Dependency, Finding, SourceFile
from repomind.domain.rules import Severity


@dataclass(frozen=True)
class DependencyResolution:
    dependencies: list[Dependency]
    findings: list[Finding]
    unresolved_imports: list[Dependency]


def _module_name(path: Path, *, src_root: bool = False) -> str:
    parts = list(path.with_suffix("").parts)
    if parts and parts[-1] == "__init__":
        parts.pop()
    if src_root and parts and parts[0] == "src":
        parts.pop(0)
    return ".".join(parts)


def _resolve_relative(source_path: Path, target: str, *, src_root: bool = False) -> str | None:
    level = len(target) - len(target.lstrip("."))
    suffix = target[level:]
    source_module = _module_name(source_path, src_root=src_root)
    package_parts = (
        source_module.split(".")
        if source_path.stem == "__init__"
        else source_module.split(".")[:-1]
    )
    ascend = max(level - 1, 0)
    if ascend >= len(package_parts) and ascend:
        return None
    if ascend:
        package_parts = package_parts[:-ascend]
    return ".".join(part for part in [*package_parts, suffix] if part)


@dataclass(frozen=True)
class _ModuleIndex:
    module_to_paths: dict[str, list[str]]
    namespace_paths: dict[str, set[str]]
    local_roots: set[str]
    src_root: bool


def _collect_modules(
    python_files: list[SourceFile], src_root: bool,
) -> tuple[dict[str, list[str]], dict[str, str], set[str]]:
    module_to_paths: dict[str, list[str]] = defaultdict(list)
    path_to_module: dict[str, str] = {}
    package_initializers: set[str] = set()
    for source in python_files:
        path = source.path.as_posix()
        module = _module_name(source.path, src_root=src_root)
        if not module:
            continue
        module_to_paths[module].append(path)
        path_to_module[path] = module
        if source.path.stem == "__init__":
            package_initializers.add(module)
    return dict(module_to_paths), path_to_module, package_initializers


def _find_duplicate_modules(module_to_paths: dict[str, list[str]]) -> list[Finding]:
    return [
        Finding(
            "DEP002",
            f"Module name '{module}' is ambiguous; matching files: {', '.join(paths)}.",
            paths[0],
            severity=Severity.WARNING,
        )
        for module, paths in sorted(module_to_paths.items())
        if len(paths) > 1
    ]


def _build_namespace_paths(
    path_to_module: dict[str, str], package_initializers: set[str],
) -> dict[str, set[str]]:
    namespace_paths: dict[str, set[str]] = defaultdict(set)
    for path, module in path_to_module.items():
        parts = module.split(".")
        for index in range(1, len(parts)):
            package = ".".join(parts[:index])
            if package not in package_initializers:
                namespace_paths[package].add(path)
    return dict(namespace_paths)


def _build_module_index(files: list[SourceFile]) -> tuple[_ModuleIndex, list[Finding]]:
    python_files = sorted(
        (item for item in files if item.language == "python"),
        key=lambda item: item.path.as_posix(),
    )
    src_root = any(
        len(item.path.parts) > 1 and item.path.parts[0] == "src"
        for item in python_files
    )
    module_to_paths, path_to_module, initializers = _collect_modules(
        python_files, src_root,
    )
    duplicate_findings = _find_duplicate_modules(module_to_paths)
    namespace_paths = _build_namespace_paths(path_to_module, initializers)
    local_roots = {module.split(".", 1)[0] for module in module_to_paths}
    local_roots.update(package.split(".", 1)[0] for package in namespace_paths)
    return (
        _ModuleIndex(
            module_to_paths=module_to_paths,
            namespace_paths=namespace_paths,
            local_roots=local_roots,
            src_root=src_root,
        ),
        duplicate_findings,
    )


def _resolve_import_target(
    target: str, index: _ModuleIndex,
) -> tuple[list[str] | None, bool]:
    if not target:
        return None, False
    module_paths = index.module_to_paths.get(target)
    if module_paths:
        if len(module_paths) > 1:
            return None, True
        return module_paths, False
    namespace_matches = index.namespace_paths.get(target)
    if namespace_matches:
        return sorted(namespace_matches), False
    return None, False


def _normalized_import_target(
    dependency: Dependency, index: _ModuleIndex,
) -> tuple[str, bool]:
    target = dependency.target
    relative = target.startswith(".")
    if relative:
        target = _resolve_relative(
            Path(dependency.source), target, src_root=index.src_root,
        ) or ""
    return target, relative


def _resolved_edges(
    dependency: Dependency, matched_paths: list[str],
) -> list[Dependency]:
    return [
        Dependency(dependency.source, path, "internal-python-import")
        for path in matched_paths
    ]


def _unresolved_import_result(
    dependency: Dependency,
    target: str,
    relative: bool,
    ambiguous: bool,
    index: _ModuleIndex,
) -> tuple[list[Dependency], Dependency | None, Finding | None]:
    parts = target.split(".") if target else []
    is_local = relative or bool(parts and parts[0] in index.local_roots)
    if not (ambiguous or is_local):
        return [], None, None
    finding = None
    if not ambiguous:
        finding = Finding(
            "DEP003",
            f"Could not resolve repository import '{dependency.target}'.",
            dependency.source,
            severity=Severity.INFO,
        )
    return [], dependency, finding


def _resolve_import(
    dependency: Dependency, index: _ModuleIndex,
) -> tuple[list[Dependency], Dependency | None, Finding | None]:
    if dependency.kind not in {"python-import", "python-import-from"}:
        return [], None, None
    target, relative = _normalized_import_target(dependency, index)
    matched_paths, ambiguous = _resolve_import_target(target, index)
    if matched_paths and not ambiguous:
        return _resolved_edges(dependency, matched_paths), None, None
    return _unresolved_import_result(
        dependency, target, relative, ambiguous, index,
    )


def resolve_python_dependencies(
    files: list[SourceFile], imports: list[Dependency],
) -> DependencyResolution:
    """Resolve repository imports and report ambiguous or unresolved local targets."""
    index, findings = _build_module_index(files)
    resolved: list[Dependency] = []
    unresolved: list[Dependency] = []
    reported_unresolved: set[tuple[str, str]] = set()
    for dependency in imports:
        edges, unresolved_import, finding = _resolve_import(dependency, index)
        resolved.extend(edges)
        if unresolved_import is None:
            continue
        unresolved.append(unresolved_import)
        key = (dependency.source, dependency.target)
        if finding is not None and key not in reported_unresolved:
            findings.append(finding)
            reported_unresolved.add(key)

    unique_edges = {
        (item.source, item.target, item.kind): item for item in resolved
    }
    return DependencyResolution(
        dependencies=[unique_edges[key] for key in sorted(unique_edges)],
        findings=findings,
        unresolved_imports=sorted(
            unresolved, key=lambda item: (item.source, item.target, item.kind)
        ),
    )


def resolve_internal_dependencies(
    files: list[SourceFile],
    dependencies: list[Dependency],
) -> list[Dependency]:
    """Backward-compatible resolver returning only resolved internal edges."""
    return resolve_python_dependencies(files, dependencies).dependencies

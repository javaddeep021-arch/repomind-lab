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


def resolve_python_dependencies(
    files: list[SourceFile], imports: list[Dependency],
) -> DependencyResolution:
    """Resolve repository imports and report ambiguous or unresolved local targets."""
    python_files = sorted(
        (item for item in files if item.language == "python"),
        key=lambda item: item.path.as_posix(),
    )
    src_root = any(
        len(item.path.parts) > 1 and item.path.parts[0] == "src"
        for item in python_files
    )

    module_to_paths: dict[str, list[str]] = defaultdict(list)
    package_initializers: set[str] = set()
    path_to_module: dict[str, str] = {}
    for source in python_files:
        path = source.path.as_posix()
        module = _module_name(source.path, src_root=src_root)
        if not module:
            continue
        module_to_paths[module].append(path)
        path_to_module[path] = module
        if source.path.stem == "__init__":
            package_initializers.add(module)

    for paths in module_to_paths.values():
        paths.sort()

    duplicate_findings: list[Finding] = []
    for module, paths in sorted(module_to_paths.items()):
        if len(paths) > 1:
            duplicate_findings.append(Finding(
                "DEP002",
                f"Module name '{module}' is ambiguous; matching files: {', '.join(paths)}.",
                paths[0],
                severity=Severity.WARNING,
            ))

    namespace_paths: dict[str, set[str]] = defaultdict(set)
    for path, module in path_to_module.items():
        parts = module.split(".")
        for index in range(1, len(parts)):
            package = ".".join(parts[:index])
            if package not in package_initializers:
                namespace_paths[package].add(path)

    resolved: list[Dependency] = []
    unresolved: list[Dependency] = []
    findings = list(duplicate_findings)
    reported_unresolved: set[tuple[str, str]] = set()
    local_roots = {
        module.split(".", 1)[0] for module in module_to_paths
    } | {
        package.split(".", 1)[0] for package in namespace_paths
    }

    for dependency in imports:
        if dependency.kind not in {"python-import", "python-import-from"}:
            continue
        target = dependency.target
        relative = target.startswith(".")
        if relative:
            target = _resolve_relative(Path(dependency.source), target, src_root=src_root) or ""

        parts = target.split(".") if target else []
        candidates = [target] if target else []
        matched_paths: list[str] | None = None
        ambiguous = False
        for candidate in candidates:
            module_paths = module_to_paths.get(candidate)
            if module_paths:
                if len(module_paths) > 1:
                    ambiguous = True
                    break
                matched_paths = module_paths
                break
            namespace_matches = namespace_paths.get(candidate)
            if namespace_matches:
                matched_paths = sorted(namespace_matches)
                break

        if matched_paths and not ambiguous:
            for target_path in matched_paths:
                resolved.append(Dependency(
                    source=dependency.source,
                    target=target_path,
                    kind="internal-python-import",
                ))
            continue

        is_local_candidate = relative or bool(parts and parts[0] in local_roots)
        if ambiguous or is_local_candidate:
            unresolved.append(dependency)
            key = (dependency.source, dependency.target)
            if key not in reported_unresolved and not ambiguous:
                findings.append(Finding(
                    "DEP003",
                    f"Could not resolve repository import '{dependency.target}'.",
                    dependency.source,
                    severity=Severity.INFO,
                ))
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


def find_circular_dependencies(dependencies: list[Dependency]) -> list[Finding]:
    """Find strongly connected components without recursive DFS."""
    graph: dict[str, set[str]] = {}

    for edge in dependencies:
        graph.setdefault(edge.source, set()).add(edge.target)
        graph.setdefault(edge.target, set())

    reverse_graph: dict[str, set[str]] = {node: set() for node in graph}
    for source, targets in graph.items():
        for target in targets:
            reverse_graph[target].add(source)

    visited: set[str] = set()
    finish_order: list[str] = []
    for start in sorted(graph):
        if start in visited:
            continue
        visited.add(start)
        stack = [(start, iter(sorted(graph[start])))]
        while stack:
            node, neighbors = stack[-1]
            neighbor = next(neighbors, None)
            if neighbor is None:
                finish_order.append(node)
                stack.pop()
            elif neighbor not in visited:
                visited.add(neighbor)
                stack.append((neighbor, iter(sorted(graph[neighbor]))))

    visited.clear()
    components: list[list[str]] = []
    for start in reversed(finish_order):
        if start in visited:
            continue
        component: list[str] = []
        stack = [start]
        visited.add(start)
        while stack:
            node = stack.pop()
            component.append(node)
            for neighbor in sorted(reverse_graph[node], reverse=True):
                if neighbor not in visited:
                    visited.add(neighbor)
                    stack.append(neighbor)
        if len(component) > 1 or start in graph[start]:
            components.append(sorted(component))

    return [
        Finding(
            rule_id="CYC001",
            message="Circular dependency detected between: " + ", ".join(component),
            file_path=component[0],
            severity=Severity.WARNING,
        )
        for component in sorted(components)
    ]

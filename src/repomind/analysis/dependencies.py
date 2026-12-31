from __future__ import annotations

from pathlib import Path

from repomind.domain.models import Dependency, Finding, SourceFile


def _module_name(path: Path) -> str:
    parts = list(path.with_suffix("").parts)
    if parts and parts[-1] == "__init__":
        parts.pop()
    # Support the common src/ package layout.
    if parts and parts[0] == "src":
        parts.pop(0)
    return ".".join(parts)


def _resolve_relative(source_path: Path, target: str) -> str:
    level = len(target) - len(target.lstrip("."))
    suffix = target[level:]
    source_module = _module_name(source_path)
    package_parts = source_module.split(".") if source_path.stem == "__init__" else source_module.split(".")[:-1]
    ascend = max(level - 1, 0)
    if ascend:
        package_parts = package_parts[:-ascend] if ascend <= len(package_parts) else []
    return ".".join(part for part in [*package_parts, suffix] if part)


def resolve_internal_dependencies(
    files: list[SourceFile],
    dependencies: list[Dependency],
) -> list[Dependency]:
    """Resolve Python imports that point to modules inside this repository."""
    module_to_path: dict[str, str] = {}
    for source in files:
        if source.language == "python":
            module_to_path[_module_name(source.path)] = source.path.as_posix()

    resolved: list[Dependency] = []
    for dependency in dependencies:
        if dependency.kind not in {"python-import", "python-import-from"}:
            continue
        target = dependency.target
        if target.startswith("."):
            target = _resolve_relative(Path(dependency.source), target)

        parts = target.split(".")
        candidates = [target]
        candidates.extend(".".join(parts[:i]) for i in range(len(parts) - 1, 0, -1))
        match = next((candidate for candidate in candidates if candidate in module_to_path), None)
        if match is None:
            continue
        resolved.append(Dependency(
            source=dependency.source,
            target=module_to_path[match],
            kind="internal-python-import",
        ))
    return resolved


def find_circular_dependencies(dependencies: list[Dependency]) -> list[Finding]:
    """Find strongly connected components without recursive DFS."""
    graph: dict[str, set[str]] = {}

    for edge in dependencies:
        if edge.kind != "internal-python-import":
            continue
        graph.setdefault(edge.source, set()).add(edge.target)
        graph.setdefault(edge.target, set())

    reverse_graph: dict[str, set[str]] = {
        node: set() for node in graph
    }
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
            rule_id="ARCH001",
            message="Circular dependency detected between: " + ", ".join(component),
            file_path=component[0],
            severity="warning",
        )
        for component in sorted(components)
    ]

"""Detect dense strongly connected groups in the production dependency graph."""

from __future__ import annotations

from collections import defaultdict

from repomind.domain.models import Dependency, Finding, SourceFile
from repomind.domain.rules import Severity


def _is_test_module(path: str) -> bool:
    normalized = path.replace("\\", "/")
    parts = normalized.split("/")
    name = parts[-1]
    return (
        any(part in {"test", "tests"} for part in parts[:-1])
        or name.startswith("test_")
        or name.endswith("_test.py")
    )


def _strongly_connected_components(
    graph: dict[str, set[str]],
) -> list[list[str]]:
    """Return deterministic SCCs using iterative Kosaraju traversal."""
    reverse: dict[str, set[str]] = {node: set() for node in graph}
    for source, targets in graph.items():
        for target in targets:
            reverse[target].add(source)

    visited: set[str] = set()
    finish: list[str] = []
    for start in sorted(graph):
        if start in visited:
            continue
        visited.add(start)
        stack = [(start, iter(sorted(graph[start])))]
        while stack:
            node, neighbors = stack[-1]
            neighbor = next(neighbors, None)
            if neighbor is None:
                finish.append(node)
                stack.pop()
            elif neighbor not in visited:
                visited.add(neighbor)
                stack.append((neighbor, iter(sorted(graph[neighbor]))))

    visited.clear()
    components: list[list[str]] = []
    for start in reversed(finish):
        if start in visited:
            continue
        component: list[str] = []
        stack = [start]
        visited.add(start)
        while stack:
            node = stack.pop()
            component.append(node)
            for neighbor in sorted(reverse[node], reverse=True):
                if neighbor not in visited:
                    visited.add(neighbor)
                    stack.append(neighbor)
        if len(component) > 1:
            components.append(sorted(component))
    return sorted(components)


def check_highly_connected_components(
    files: list[SourceFile],
    dependencies: list[Dependency],
    *,
    min_component_size: int = 3,
    min_density: float = 0.5,
) -> list[Finding]:
    """Flag production SCCs that are both large enough and internally dense.

    Density is unique directed internal edges divided by n * (n - 1).
    A component must also be strongly connected. This is intentionally distinct
    from cycle detection: sparse cycles remain CYC001 findings only.
    """
    if type(min_component_size) is not int or min_component_size < 2:
        raise ValueError("Graph minimum component size must be an integer of at least 2.")
    if (
        isinstance(min_density, bool)
        or not isinstance(min_density, (int, float))
        or not 0 < min_density <= 1
    ):
        raise ValueError("Graph minimum density must be a number greater than 0 and at most 1.")

    production_paths = {
        item.path.as_posix()
        for item in files
        if item.language == "python" and not _is_test_module(item.path.as_posix())
    }
    graph: dict[str, set[str]] = {path: set() for path in production_paths}
    for edge in dependencies:
        if edge.source in production_paths and edge.target in production_paths:
            if edge.source != edge.target:
                graph[edge.source].add(edge.target)

    findings: list[Finding] = []
    for component in _strongly_connected_components(graph):
        size = len(component)
        if size < min_component_size:
            continue
        members = set(component)
        edge_count = sum(
            1 for source in component for target in graph[source] if target in members
        )
        possible_edges = size * (size - 1)
        density = edge_count / possible_edges
        if density < min_density:
            continue
        findings.append(Finding(
            rule_id="GRAPH001",
            message=(
                f"Dense dependency component contains {size} mutually reachable modules "
                f"and {edge_count} internal directed edges (density {density:.0%}; "
                f"minimum {float(min_density):.0%}); review whether this group has "
                "clear module boundaries."
            ),
            file_path=component[0],
            severity=Severity.WARNING,
        ))
    return findings

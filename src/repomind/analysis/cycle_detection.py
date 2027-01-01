from __future__ import annotations

from repomind.domain.models import Dependency, Finding
from repomind.domain.rules import Severity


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

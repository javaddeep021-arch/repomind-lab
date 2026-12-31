from __future__ import annotations

import json

from repomind.domain.models import Dependency


def dependency_graph_data(dependencies: list[Dependency]) -> dict[str, list[dict[str, str]]]:
    """Return a stable, JSON-serializable representation of internal dependencies."""
    edges = [
        {"source": edge.source, "target": edge.target}
        for edge in dependencies
        if edge.kind == "internal-python-import"
    ]
    edges.sort(key=lambda edge: (edge["source"], edge["target"]))
    nodes = sorted({value for edge in edges for value in (edge["source"], edge["target"])})
    return {"nodes": nodes, "edges": edges}


def render_dependency_graph_json(dependencies: list[Dependency]) -> str:
    """Render internal dependency graph as formatted JSON."""
    return json.dumps(dependency_graph_data(dependencies), indent=2)


def _dot_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def render_dependency_graph_dot(dependencies: list[Dependency]) -> str:
    """Render internal dependencies as a Graphviz DOT directed graph."""
    graph = dependency_graph_data(dependencies)
    lines = ["digraph RepoMind {", "  rankdir=LR;", '  node [shape="box"];']
    for node in graph["nodes"]:
        lines.append(f'  "{_dot_escape(node)}";')
    for edge in graph["edges"]:
        lines.append(
            f'  "{_dot_escape(edge["source"])}" -> "{_dot_escape(edge["target"])}";'
        )
    lines.append("}")
    return "\n".join(lines) + "\n"

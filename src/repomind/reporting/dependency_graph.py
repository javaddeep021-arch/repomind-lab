from __future__ import annotations

import json
import math
from html import escape

from repomind.domain.models import Dependency


def dependency_graph_data(dependencies: list[Dependency]) -> dict[str, list[dict[str, str]]]:
    """Return a stable, JSON-serializable representation of internal dependencies."""
    edge_pairs = {
        (edge.source, edge.target)
        for edge in dependencies
        if edge.kind == "internal-python-import"
    }
    edges = [
        {"source": source, "target": target}
        for source, target in sorted(edge_pairs)
    ]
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


def render_dependency_graph_svg(dependencies: list[Dependency]) -> str:
    """Render internal module dependencies as a self-contained SVG diagram."""
    graph = dependency_graph_data(dependencies)
    nodes = graph["nodes"]
    if not nodes:
        return '<p class="note">No internal dependencies to visualize.</p>'

    node_width, node_height = 190, 48
    radius = max(190, len(nodes) * 28)
    width = max(760, int(radius * 2 + node_width + 80))
    height = max(520, int(radius * 2 + node_height + 80))
    center_x, center_y = width / 2, height / 2
    positions = {
        node: (
            center_x + radius * math.cos(2 * math.pi * index / len(nodes) - math.pi / 2),
            center_y + radius * math.sin(2 * math.pi * index / len(nodes) - math.pi / 2),
        )
        for index, node in enumerate(nodes)
    }

    lines = [
        f'<svg class="dependency-graph" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Internal module dependency graph" viewBox="0 0 {width} {height}">',
        '<defs><marker id="repo-arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#718096"/></marker></defs>',
    ]
    for edge in graph["edges"]:
        x1, y1 = positions[edge["source"]]
        x2, y2 = positions[edge["target"]]
        lines.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#8795aa" stroke-width="1.6" marker-end="url(#repo-arrow)"><title>{escape(edge["source"])} imports {escape(edge["target"])}</title></line>'
        )
    node_ids = {node: f"module-{index}" for index, node in enumerate(nodes)}
    for node in nodes:
        x, y = positions[node]
        label = node if len(node) <= 27 else "…" + node[-26:]
        left, top = x - node_width / 2, y - node_height / 2
        lines.append(
            f'<a href="#{node_ids[node]}" aria-label="Show details for {escape(node, quote=True)}"><g><title>{escape(node)}</title><rect x="{left:.1f}" y="{top:.1f}" width="{node_width}" height="{node_height}" rx="9" fill="#eaf1ff" stroke="#4776bd" stroke-width="1.5"/><text x="{x:.1f}" y="{y + 5:.1f}" text-anchor="middle" font-size="12" fill="#19345b">{escape(label)}</text></g></a>'
        )
    lines.append('</svg>')
    return "\n".join(lines)

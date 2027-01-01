from __future__ import annotations

from collections import Counter
from html import escape
from pathlib import Path

from repomind.analysis.health import calculate_health_score, health_label
from repomind.domain.models import AnalysisResult
from repomind.reporting.dependency_graph import dependency_graph_data, render_dependency_graph_svg


def _render_module_details(result: AnalysisResult) -> str:
    graph = dependency_graph_data(result.dependencies)
    metrics = {item.file_path: item for item in result.module_metrics}
    sections: list[str] = []
    for index, node in enumerate(graph["nodes"]):
        outgoing = sorted({edge["target"] for edge in graph["edges"] if edge["source"] == node})
        incoming = sorted({edge["source"] for edge in graph["edges"] if edge["target"] == node})
        metric = metrics.get(node)
        fan_in = metric.fan_in if metric else len(incoming)
        fan_out = metric.fan_out if metric else len(outgoing)
        imported_by = ", ".join(escape(value) for value in incoming) or "None"
        imports = ", ".join(escape(value) for value in outgoing) or "None"
        sections.append(
            f'<details class="module-detail" id="module-{index}">'
            f'<summary>{escape(node)}</summary>'
            f'<p>Fan-in: <strong>{fan_in}</strong> · Fan-out: <strong>{fan_out}</strong></p>'
            f'<p><strong>Imports:</strong> {imports}</p>'
            f'<p><strong>Imported by:</strong> {imported_by}</p>'
            '</details>'
        )
    return "".join(sections) or '<p class="note">No module details available.</p>'


def render_html_report(result: AnalysisResult, root: str | Path) -> str:
    """Render a standalone HTML repository analysis report."""
    languages = Counter(item.language for item in result.files)
    findings = sorted(
        result.findings,
        key=lambda item: (item.file_path, item.line or 0, item.rule_id),
    )
    complexity = sorted(
        result.complexity,
        key=lambda item: (item.file_path, item.line, item.name),
    )
    metrics = sorted(result.module_metrics, key=lambda item: item.file_path)
    symbols = sorted(
        result.symbols,
        key=lambda item: (item.file_path, item.line, item.kind, item.name),
    )
    internal = sorted(
        (item for item in result.dependencies
         if item.kind == "internal-python-import"),
        key=lambda item: (item.source, item.target),
    )

    score = calculate_health_score(result)
    graph_svg = render_dependency_graph_svg(result.dependencies)
    module_details = _render_module_details(result)

    def e(value: object) -> str:
        return escape(str(value))

    language_rows = "".join(
        f"<tr><td>{e(name)}</td><td>{count}</td></tr>"
        for name, count in sorted(languages.items())
    ) or '<tr><td colspan="2">No supported source files found.</td></tr>'

    finding_rows = "".join(
        f"<tr><td>{e(item.severity)}</td><td>{e(item.rule_id)}</td>"
        f"<td>{e(item.file_path)}:{e(item.line or '')}</td>"
        f"<td>{e(item.message)}</td></tr>"
        for item in findings
    ) or '<tr><td colspan="4">No findings.</td></tr>'

    complexity_rows = "".join(
        f"<tr><td>{e(item.name)}</td>"
        f"<td>{e(item.file_path)}:{item.line}-{item.end_line}</td>"
        f"<td>{item.score}</td><td>{e(item.level)}</td></tr>"
        for item in complexity
    ) or '<tr><td colspan="4">No functions analyzed.</td></tr>'

    metric_rows = "".join(
        f"<tr><td>{e(item.file_path)}</td>"
        f"<td>{item.fan_in}</td><td>{item.fan_out}</td></tr>"
        for item in metrics
    ) or '<tr><td colspan="3">No module metrics.</td></tr>'

    symbol_rows = "".join(
        f"<tr><td>{e(item.kind)}</td><td>{e(item.name)}</td>"
        f"<td>{e(item.file_path)}:{item.line}</td></tr>"
        for item in symbols
    ) or '<tr><td colspan="3">No Python symbols detected.</td></tr>'

    dependency_rows = "".join(
        f"<tr><td>{e(item.source)}</td><td>{e(item.target)}</td></tr>"
        for item in internal
    ) or '<tr><td colspan="2">No internal dependencies.</td></tr>'

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>RepoMind Analysis Report</title>
<style>
:root {{ color-scheme: light; font-family: system-ui, sans-serif; }}
body {{ margin: 0; background: #f3f5f9; color: #202938; }}
main {{ max-width: 1100px; margin: 35px auto; padding: 24px; }}
header, section {{ background: white; padding: 22px; margin-bottom: 18px;
border-radius: 12px; box-shadow: 0 2px 12px #1720330d; }}
h1 {{ margin-top: 0; color: #174ea6; }}
h2 {{ color: #174ea6; }}
.cards {{ display: grid; grid-template-columns: repeat(auto-fit,minmax(150px,1fr)); gap: 12px; }}
.card {{ background: #edf3ff; padding: 16px; border-radius: 9px; }}
.card strong {{ display: block; font-size: 25px; margin-top: 6px; }}
table {{ border-collapse: collapse; width: 100%; overflow-wrap: anywhere; }}
th, td {{ text-align: left; padding: 10px; border-bottom: 1px solid #e5e8ef; }}
th {{ background: #f1f4f9; }}
.note {{ color: #596579; }}
.graph-wrap {{ overflow: auto; border: 1px solid #e5e8ef; border-radius: 9px; background: #fbfcff; }}
.dependency-graph {{ display: block; width: 100%; min-width: 700px; height: auto; }}
.module-detail {{ border-bottom: 1px solid #e5e8ef; padding: 12px 4px; }}
.module-detail summary {{ cursor: pointer; color: #174ea6; font-weight: 600; overflow-wrap: anywhere; }}
.module-detail p {{ margin: 8px 0 4px 18px; overflow-wrap: anywhere; }}
footer {{ text-align: center; color: #697386; padding: 20px; }}
</style>
</head>
<body>
<main>
<header>
<h1>RepoMind Analysis Report</h1>
<p>Repository: <code>{e(Path(root).expanduser().resolve())}</code></p>
<div class="cards">
<div class="card">Source files<strong>{len(result.files)}</strong></div>
<div class="card">Total lines<strong>{sum(x.line_count for x in result.files)}</strong></div>
<div class="card">Python symbols<strong>{len(symbols)}</strong></div>
<div class="card">Findings<strong>{len(findings)}</strong></div>
<div class="card">Health score<strong>{score}/100</strong></div>
</div>
<p><strong>{e(health_label(score))}</strong></p>
<p class="note">The score is a triage indicator based on finding severity, not a complete measure of code quality.</p>
</header>
<section><h2>Languages</h2><table>
<tr><th>Language</th><th>Files</th></tr>{language_rows}</table></section>
<section><h2>Findings</h2><table>
<tr><th>Severity</th><th>Rule</th><th>Location</th><th>Message</th></tr>{finding_rows}</table></section>
<section><h2>Function complexity</h2><table>
<tr><th>Function</th><th>Location</th><th>Score</th><th>Level</th></tr>{complexity_rows}</table></section>
<section><h2>Module coupling</h2><table>
<tr><th>Python file</th><th>Fan-in</th><th>Fan-out</th></tr>{metric_rows}</table></section>
<section><h2>Dependency graph</h2><p class="note">Arrows show internal Python imports. Scroll horizontally on smaller screens.</p><div class="graph-wrap">{graph_svg}</div></section>
<section><h2>Module details</h2><p class="note">Select a node in the graph to jump to its details, or expand a module below.</p>{module_details}</section>
<section><h2>Python symbols</h2><table>
<tr><th>Kind</th><th>Name</th><th>Location</th></tr>{symbol_rows}</table></section>
<section><h2>Internal dependencies</h2><table>
<tr><th>Source</th><th>Target</th></tr>{dependency_rows}</table></section>
<footer>Generated by RepoMind</footer>
</main>
</body>
</html>
"""

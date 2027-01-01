from __future__ import annotations

from pathlib import Path

from repomind.domain.models import AnalysisResult
from repomind.reporting.contracts import ReportContext, build_report_context


def render_markdown_report(
    result: AnalysisResult, root: str | Path, context: ReportContext | None = None
) -> str:
    """Render a deterministic Markdown summary of a repository analysis."""
    context = context or build_report_context(result, root)
    languages = context.languages
    total_lines = context.total_lines
    internal = context.internal_dependencies
    findings = context.findings
    symbols = context.symbols
    metrics = context.module_metrics
    complexity = context.complexity
    score = context.health_score

    lines = [
        "# RepoMind analysis report",
        "",
        f"**Repository:** `{context.root}`",
        f"**Source files:** {len(result.files)}",
        f"**Total lines:** {total_lines}",
        f"**Internal dependencies:** {len(internal)}",
        f"**Unresolved local imports:** {context.unresolved_import_count}",
        f"**Python symbols:** {len(symbols)}",
        f"**Python modules measured:** {len(metrics)}",
        f"**Findings:** {len(findings)}",
        f"**Analysis health score:** {score}/100 ({context.health_label})",
        "",
        "> The score is a triage indicator based on finding severity, not a complete measure of code quality.",
        "",
        "## Languages",
        "",
    ]
    if languages:
        lines.extend(f"- **{name}:** {count} file(s)" for name, count in languages)
    else:
        lines.append("- No supported source files found.")

    lines.extend(["", "## Module coupling", ""])
    if metrics:
        lines.extend([
            "| Python file | Fan-in | Fan-out | Coupling score |",
            "|---|---:|---:|---:|",
        ])
        lines.extend(
            f"| `{item.file_path}` | {item.fan_in} | {item.fan_out} | {item.coupling_score} |"
            for item in sorted(metrics, key=lambda value: (-value.coupling_score, value.file_path))
        )
    else:
        lines.append("No Python modules measured.")

    lines.extend(["", "## Python symbols", ""])
    if symbols:
        for symbol in symbols:
            parent = f" (inside `{symbol.parent}`)" if symbol.parent else ""
            lines.append(
                f"- **{symbol.kind}** `{symbol.name}` — `{symbol.file_path}:{symbol.line}`"
                f" (ends at line {symbol.end_line}){parent}"
            )
    else:
        lines.append("No Python classes or functions detected.")

    lines.extend(["", "## Function complexity", ""])
    lines.append(f"**Functions analyzed for complexity:** {len(complexity)}")
    lines.append("")
    if complexity:
        lines.extend([
            "| Function | Location | Score | Level |",
            "|---|---|---:|---|",
        ])
        lines.extend(
            f"| `{item.name}` | `{item.file_path}:{item.line}-{item.end_line}` | {item.score} | {item.level} |"
            for item in complexity
        )
    else:
        lines.append("No Python functions analyzed for complexity.")

    lines.extend(["", "## Findings", ""])
    if findings:
        for finding in findings:
            location = f":{finding.line}" if finding.line else ""
            lines.append(
                f"- **{finding.severity.upper()} `{finding.rule_id}`** "
                f"`{finding.file_path}{location}` — {finding.message}"
            )
    else:
        lines.append("No findings.")

    lines.extend(["", "## Internal dependencies", ""])
    if internal:
        for edge in internal:
            lines.append(f"- `{edge.source}` → `{edge.target}`")
    else:
        lines.append("No internal Python dependencies detected.")

    lines.append("")
    return "\n".join(lines)

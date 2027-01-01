from __future__ import annotations

from collections import Counter
from pathlib import Path

from repomind.analysis.health import calculate_health_score, health_label
from repomind.domain.models import AnalysisResult


def render_markdown_report(result: AnalysisResult, root: str | Path) -> str:
    """Render a deterministic Markdown summary of a repository analysis."""
    languages = Counter(item.language for item in result.files)
    total_lines = sum(item.line_count for item in result.files)
    internal = [item for item in result.dependencies if item.kind == "internal-python-import"]
    findings = sorted(result.findings, key=lambda item: (item.file_path, item.line or 0, item.rule_id))
    symbols = sorted(result.symbols, key=lambda item: (item.file_path, item.line, item.kind, item.name))
    metrics = sorted(result.module_metrics, key=lambda item: item.file_path)
    complexity = sorted(result.complexity, key=lambda item: (item.file_path, item.line, item.name))
    score = calculate_health_score(result)

    lines = [
        "# RepoMind analysis report",
        "",
        f"**Repository:** `{Path(root).expanduser().resolve()}`",
        f"**Source files:** {len(result.files)}",
        f"**Total lines:** {total_lines}",
        f"**Internal dependencies:** {len(internal)}",
        f"**Python symbols:** {len(symbols)}",
        f"**Python modules measured:** {len(metrics)}",
        f"**Findings:** {len(findings)}",
        f"**Analysis health score:** {score}/100 ({health_label(score)})",
        "",
        "> The score is a triage indicator based on finding severity, not a complete measure of code quality.",
        "",
        "## Languages",
        "",
    ]
    if languages:
        lines.extend(f"- **{name}:** {count} file(s)" for name, count in sorted(languages.items()))
    else:
        lines.append("- No supported source files found.")

    lines.extend(["", "## Module coupling", ""])
    if metrics:
        lines.extend([
            "| Python file | Fan-in | Fan-out |",
            "|---|---:|---:|",
        ])
        lines.extend(
            f"| `{item.file_path}` | {item.fan_in} | {item.fan_out} |"
            for item in metrics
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
        for edge in sorted(internal, key=lambda item: (item.source, item.target)):
            lines.append(f"- `{edge.source}` → `{edge.target}`")
    else:
        lines.append("No internal Python dependencies detected.")

    lines.append("")
    return "\n".join(lines)

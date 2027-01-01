import argparse
import json
from pathlib import Path
from typing import Protocol

from repomind.application.use_cases.analyze_repository import analyze_repository
from repomind.domain.config import AnalysisConfig
from repomind.reporting.dependency_graph import render_dependency_graph_dot
from repomind.reporting.markdown import render_markdown_report
from repomind.reporting.html import render_html_report
from repomind.reporting.contracts import ReportContext, build_report_context
from repomind.reporting.pdf import ensure_pdf_available, render_pdf_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="repomind", description="Inspect a source repository locally.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    analyze = subparsers.add_parser("analyze", help="Scan source files.")
    analyze.add_argument("path", nargs="?", default=".")
    analyze.add_argument("--json", action="store_true", help="Print JSON.")
    analyze.add_argument("--config", metavar="FILE", help="Load versioned analysis options from a JSON file.")
    analyze.add_argument("--include", dest="include_patterns", action="append", default=[], metavar="GLOB", help="Include paths matching GLOB (repeatable).")
    analyze.add_argument("--exclude", dest="exclude_patterns", action="append", default=[], metavar="GLOB", help="Exclude paths matching GLOB (repeatable).")
    analyze.add_argument("--graph-dot", metavar="FILE", help="Write the internal dependency graph as a Graphviz DOT file.")
    analyze.add_argument("--markdown", metavar="FILE", help="Write a Markdown analysis report to FILE.")
    analyze.add_argument("--html", metavar="FILE", help="Write an HTML analysis report to FILE.")
    analyze.add_argument("--pdf", metavar="FILE", help="Write a PDF report (requires the pdf extra).")
    return parser


def _render_graph_dot(result, context: ReportContext) -> str:
    return render_dependency_graph_dot(list(context.internal_dependencies))


def _render_markdown(result, context: ReportContext) -> str:
    return render_markdown_report(result, context.root, context)


def _render_html(result, context: ReportContext) -> str:
    return render_html_report(result, context.root, context)


class ReportRenderer(Protocol):
    def __call__(self, result, context: ReportContext) -> str: ...


REPORT_RENDERERS: dict[str, tuple[str, ReportRenderer]] = {
    "graph_dot": ("Dependency graph", _render_graph_dot),
    "markdown": ("Markdown report", _render_markdown),
    "html": ("HTML report", _render_html),
}


def write_requested_reports(args: argparse.Namespace, result, context: ReportContext) -> int:
    # Check the optional dependency before creating any of the requested outputs.
    if args.pdf:
        try:
            ensure_pdf_available()
        except RuntimeError as error:
            print(f"error: could not write PDF report: {error}")
            return 2

    rendered_outputs = []
    for option, (description, renderer) in REPORT_RENDERERS.items():
        output = getattr(args, option)
        if output:
            rendered_outputs.append((Path(output).expanduser(), renderer(result, context), description))

    for output_path, content, description in rendered_outputs:
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(content, encoding="utf-8")
        except OSError as error:
            print(f"error: could not write {description.lower()}: {error}")
            return 2
        print(f"{description} written to: {output_path.resolve()}")

    if args.pdf:
        try:
            output_path = render_pdf_report(result, context.root, args.pdf, context)
        except (OSError, RuntimeError) as error:
            print(f"error: could not write PDF report: {error}")
            return 2
        print(f"PDF report written to: {output_path}")
    return 0


def build_json_report(args: argparse.Namespace, result, context: ReportContext) -> dict:
    return {
        "root": str(context.root),
        "file_count": len(result.files),
        "total_lines": context.total_lines,
        "languages": dict(context.languages),
        "files": [
            {"path": item.path.as_posix(), "language": item.language, "line_count": item.line_count}
            for item in result.files
        ],
        "symbols": [
            {"name": item.name, "kind": item.kind, "file_path": item.file_path,
             "line": item.line, "end_line": item.end_line, "parent": item.parent}
            for item in context.symbols
        ],
        "symbol_count": len(context.symbols),
        "complexity_count": len(context.complexity),
        "complexity": [
            {"name": item.name, "file_path": item.file_path, "line": item.line,
             "end_line": item.end_line, "score": item.score, "level": item.level}
            for item in context.complexity
        ],
        "module_metrics": [
            {"file_path": item.file_path, "fan_in": item.fan_in, "fan_out": item.fan_out}
            for item in context.module_metrics
        ],
        "dependencies": [
            {"source": item.source, "target": item.target, "kind": item.kind}
            for item in result.dependencies
        ],
        "raw_import_count": len(context.raw_imports),
        "internal_dependency_count": len(context.internal_dependencies),
        "findings": [
            {"rule_id": item.rule_id, "message": item.message, "file_path": item.file_path,
             "line": item.line, "severity": item.severity}
            for item in context.findings
        ],
        "health_score": context.health_score,
        "health_label": context.health_label,
    }


def print_text_report(args: argparse.Namespace, result, context: ReportContext) -> None:
    print(f"RepoMind analysis: {context.root}")
    print(f"Source files: {len(result.files)}")
    print(f"Total lines:  {context.total_lines}")
    for language, count in context.languages:
        print(f"  {language}: {count} file(s)")
    print(f"Python symbols: {len(context.symbols)}")
    print(f"Python modules measured: {len(context.module_metrics)}")
    print(f"Python imports: {len(context.raw_imports)}")
    print(f"Internal dependencies: {len(context.internal_dependencies)}")
    print(f"Findings: {len(context.findings)}")
    for finding in context.findings:
        location = f":{finding.line}" if finding.line else ""
        print(f"  [{finding.severity}] {finding.rule_id} {finding.file_path}{location}: {finding.message}")
    if not context.languages:
        print("No supported source files found.")


def main() -> int:
    args = build_parser().parse_args()
    try:
        if args.config:
            options = AnalysisConfig.from_file(args.config)
        else:
            config_path = Path(args.path).expanduser() / "repomind.json"
            options = AnalysisConfig.from_file(config_path) if config_path.is_file() else AnalysisConfig()
        options = options.with_cli_patterns(args.include_patterns, args.exclude_patterns)
        result = analyze_repository(Path(args.path), options)
    except (FileNotFoundError, NotADirectoryError, ValueError) as error:
        print(f"error: {error}")
        return 2

    context = build_report_context(result, args.path)
    write_status = write_requested_reports(args, result, context)
    if write_status:
        return write_status
    if args.json:
        report = build_json_report(args, result, context)
        print(json.dumps(report, indent=2))
        return 0
    print_text_report(args, result, context)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

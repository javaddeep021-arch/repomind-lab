import argparse
import json
from collections import Counter
from pathlib import Path

from repomind.analysis.health import calculate_health_score, health_label
from repomind.application.use_cases.analyze_repository import analyze_repository
from repomind.domain.config import AnalysisConfig
from repomind.reporting.dependency_graph import render_dependency_graph_dot
from repomind.reporting.markdown import render_markdown_report
from repomind.reporting.html import render_html_report
from repomind.reporting.pdf import render_pdf_report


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


def write_requested_reports(args: argparse.Namespace, result, internal: list) -> int:
    reports = (
        (args.graph_dot, render_dependency_graph_dot(internal), "Dependency graph"),
        (args.markdown, render_markdown_report(result, args.path), "Markdown report"),
        (args.html, render_html_report(result, args.path), "HTML report"),
    )
    for output, content, description in reports:
        if not output:
            continue
        output_path = Path(output).expanduser()
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(content, encoding="utf-8")
        except OSError as error:
            print(f"error: could not write {description.lower()}: {error}")
            return 2
        print(f"{description} written to: {output_path.resolve()}")
    if args.pdf:
        try:
            output_path = render_pdf_report(result, args.path, args.pdf)
        except (OSError, RuntimeError) as error:
            print(f"error: could not write PDF report: {error}")
            return 2
        print(f"PDF report written to: {output_path}")
    return 0


def build_json_report(args: argparse.Namespace, result, languages: Counter, total_lines: int,
                      raw_imports: list, internal: list) -> dict:
    score = calculate_health_score(result)
    return {
        "root": str(Path(args.path).expanduser().resolve()),
        "file_count": len(result.files),
        "total_lines": total_lines,
        "languages": dict(sorted(languages.items())),
        "files": [
            {"path": item.path.as_posix(), "language": item.language, "line_count": item.line_count}
            for item in result.files
        ],
        "symbols": [
            {"name": item.name, "kind": item.kind, "file_path": item.file_path,
             "line": item.line, "end_line": item.end_line, "parent": item.parent}
            for item in result.symbols
        ],
        "symbol_count": len(result.symbols),
        "complexity_count": len(result.complexity),
        "complexity": [
            {"name": item.name, "file_path": item.file_path, "line": item.line,
             "end_line": item.end_line, "score": item.score, "level": item.level}
            for item in sorted(result.complexity, key=lambda value: (value.file_path, value.line, value.name))
        ],
        "module_metrics": [
            {"file_path": item.file_path, "fan_in": item.fan_in, "fan_out": item.fan_out}
            for item in result.module_metrics
        ],
        "dependencies": [
            {"source": item.source, "target": item.target, "kind": item.kind}
            for item in result.dependencies
        ],
        "raw_import_count": len(raw_imports),
        "internal_dependency_count": len(internal),
        "findings": [
            {"rule_id": item.rule_id, "message": item.message, "file_path": item.file_path,
             "line": item.line, "severity": item.severity}
            for item in result.findings
        ],
        "health_score": score,
        "health_label": health_label(score),
    }


def print_text_report(args: argparse.Namespace, result, languages: Counter, total_lines: int,
                      raw_imports: list, internal: list) -> None:
    print(f"RepoMind analysis: {Path(args.path).expanduser().resolve()}")
    print(f"Source files: {len(result.files)}")
    print(f"Total lines:  {total_lines}")
    for language, count in sorted(languages.items()):
        print(f"  {language}: {count} file(s)")
    print(f"Python symbols: {len(result.symbols)}")
    print(f"Python modules measured: {len(result.module_metrics)}")
    print(f"Python imports: {len(raw_imports)}")
    print(f"Internal dependencies: {len(internal)}")
    print(f"Findings: {len(result.findings)}")
    for finding in result.findings:
        location = f":{finding.line}" if finding.line else ""
        print(f"  [{finding.severity}] {finding.rule_id} {finding.file_path}{location}: {finding.message}")
    if not languages:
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

    languages = Counter(item.language for item in result.files)
    total_lines = sum(item.line_count for item in result.files)
    raw_imports = [item for item in result.dependencies if item.kind != "internal-python-import"]
    internal = [item for item in result.dependencies if item.kind == "internal-python-import"]

    write_status = write_requested_reports(args, result, internal)
    if write_status:
        return write_status
    if args.json:
        report = build_json_report(args, result, languages, total_lines, raw_imports, internal)
        print(json.dumps(report, indent=2))
        return 0
    print_text_report(args, result, languages, total_lines, raw_imports, internal)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

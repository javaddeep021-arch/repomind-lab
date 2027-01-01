import argparse
import json
from pathlib import Path
from typing import Protocol

from repomind.api import analyze_repository
from repomind.analysis.baseline import compare_with_baseline, load_baseline
from repomind.analysis.history import build_history_snapshot, record_history
from repomind.domain.config import AnalysisConfig
from repomind.infrastructure.git_history import analyze_git_history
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
    analyze.add_argument("--baseline", metavar="FILE", help="Compare against a previous RepoMind JSON report.")
    analyze.add_argument("--history", metavar="FILE", help="Append a local quality snapshot and compare it with the previous run.")
    analyze.add_argument("--git-history", action="store_true", help="Include committed Git churn from the last 90 days.")
    analyze.add_argument("--git-history-days", type=int, default=90, metavar="DAYS", help="Git history window in days (default: 90).")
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
    report = result.to_dict()
    report.update({
        "root": str(context.root),
        "file_count": len(result.files),
        "total_lines": context.total_lines,
        "languages": dict(context.languages),
        "symbol_count": len(context.symbols),
        "complexity_count": len(context.complexity),
        "raw_import_count": len(context.raw_imports),
        "internal_dependency_count": len(context.internal_dependencies),
        "unresolved_import_count": context.unresolved_import_count,
        "health_score": context.health_score,
        "health_label": context.health_label,
    })
    return report


def print_text_report(args: argparse.Namespace, result, context: ReportContext, baseline_comparison=None, history_comparison=None) -> None:
    print(f"RepoMind analysis: {context.root}")
    print(f"Source files: {len(result.files)}")
    print(f"Total lines:  {context.total_lines}")
    for language, count in context.languages:
        print(f"  {language}: {count} file(s)")
    print(f"Python symbols: {len(context.symbols)}")
    print(f"Python modules measured: {len(context.module_metrics)}")
    hotspot_paths = {item.file_path for item in context.findings if item.rule_id == "COUPLING001"}
    hotspots = sorted(
        (item for item in context.module_metrics if item.file_path in hotspot_paths),
        key=lambda item: (-item.coupling_score, item.file_path),
    )
    if hotspots:
        print(f"Coupling hotspots: {len(hotspots)}")
        for item in hotspots[:10]:
            print(f"  {item.file_path}: fan-in {item.fan_in}, fan-out {item.fan_out}, score {item.coupling_score}")
    print(f"Python imports: {len(context.raw_imports)}")
    print(f"Internal dependencies: {len(context.internal_dependencies)}")
    print(f"Unresolved local imports: {context.unresolved_import_count}")
    print(f"Findings: {len(context.findings)}")
    for finding in context.findings:
        location = f":{finding.line}" if finding.line else ""
        print(f"  [{finding.severity}] {finding.rule_id} {finding.file_path}{location}: {finding.message}")
    if not context.languages:
        print("No supported source files found.")
    if getattr(args, "git_history", False):
        history = args.git_history_summary
        print(f"Git history (last {history.since_days} days):")
        print(f"  Commits: {history.commit_count}; files changed: {history.files_changed}")
        print(f"  Churn: +{history.additions} / -{history.deletions} lines")
        for item in history.hotspots:
            print(f"  {item.path}: {item.commits} commits, +{item.additions}/-{item.deletions} lines")
    if history_comparison is not None:
        print("Quality history:")
        print(f"  Recorded runs: {history_comparison['recorded_runs']}")
        if history_comparison["previous_run"]:
            for label, key in (("Health score", "health_score_delta"), ("Findings", "finding_count_delta"), ("Files", "file_count_delta"), ("Lines", "total_lines_delta")):
                print(f"  {label} change: {history_comparison[key]:+d}")
        else:
            print("  First snapshot for this repository.")
    if baseline_comparison is not None:
        delta = baseline_comparison["health_score_delta"]
        sign = "+" if delta > 0 else ""
        print("Baseline comparison:")
        print(f"  New findings: {baseline_comparison['new_finding_count']}")
        print(f"  Resolved findings: {baseline_comparison['resolved_finding_count']}")
        print(f"  Health score change: {sign}{delta} ({baseline_comparison['previous_health_score']} -> {baseline_comparison['current_health_score']})")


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

    git_history = None
    if args.git_history:
        try:
            git_history = analyze_git_history(args.path, args.git_history_days)
        except ValueError as error:
            print(f"error: {error}")
            return 2
        args.git_history_summary = git_history

    context = build_report_context(result, args.path)
    baseline_comparison = None
    if args.baseline:
        try:
            baseline = load_baseline(args.baseline)
            baseline_comparison = compare_with_baseline(result, context.health_score, baseline)
        except ValueError as error:
            print(f"error: {error}")
            return 2
    history_comparison = None
    if args.history:
        try:
            snapshot = build_history_snapshot(result, args.path, context.health_score)
            history_comparison = record_history(args.history, snapshot)
        except ValueError as error:
            print(f"error: {error}")
            return 2
    write_status = write_requested_reports(args, result, context)
    if write_status:
        return write_status
    if args.json:
        report = build_json_report(args, result, context)
        if baseline_comparison is not None:
            report["baseline_comparison"] = baseline_comparison
        if history_comparison is not None:
            report["quality_history"] = history_comparison
        if git_history is not None:
            report["git_history"] = {
                "since_days": git_history.since_days, "commit_count": git_history.commit_count,
                "files_changed": git_history.files_changed, "additions": git_history.additions,
                "deletions": git_history.deletions,
                "hotspots": [
                    {"path": item.path, "commits": item.commits, "additions": item.additions,
                     "deletions": item.deletions, "changed_lines": item.changed_lines}
                    for item in git_history.hotspots
                ],
            }
        print(json.dumps(report, indent=2))
        return 0
    print_text_report(args, result, context, baseline_comparison, history_comparison)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

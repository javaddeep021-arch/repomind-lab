import argparse
import json
from pathlib import Path
from typing import Protocol

from repomind.api import analyze_repository
from repomind.cli.presentation import build_json_report, print_text_report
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



def _analyze(args: argparse.Namespace):
    if args.config:
        options = AnalysisConfig.from_file(args.config)
    else:
        config_path = Path(args.path).expanduser() / "repomind.json"
        options = AnalysisConfig.from_file(config_path) if config_path.is_file() else AnalysisConfig()
    options = options.with_cli_patterns(args.include_patterns, args.exclude_patterns)
    return analyze_repository(Path(args.path), options)


def _load_git_history(args: argparse.Namespace):
    if not args.git_history:
        return None
    history = analyze_git_history(args.path, args.git_history_days)
    args.git_history_summary = history
    return history


def _build_comparisons(args, result, context):
    baseline_comparison = None
    if args.baseline:
        baseline = load_baseline(args.baseline)
        baseline_comparison = compare_with_baseline(result, context.health_score, baseline)
    history_comparison = None
    if args.history:
        snapshot = build_history_snapshot(result, args.path, context.health_score)
        history_comparison = record_history(args.history, snapshot)
    return baseline_comparison, history_comparison


def main() -> int:
    args = build_parser().parse_args()
    try:
        result = _analyze(args)
        git_history = _load_git_history(args)
        context = build_report_context(result, args.path)
        baseline_comparison, history_comparison = _build_comparisons(args, result, context)
    except (FileNotFoundError, NotADirectoryError, ValueError) as error:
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

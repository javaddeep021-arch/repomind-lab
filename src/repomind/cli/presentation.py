from __future__ import annotations

import argparse

from repomind.reporting.contracts import ReportContext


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


def _print_coupling_hotspots(context: ReportContext) -> None:
    hotspot_paths = {item.file_path for item in context.findings if item.rule_id == "COUPLING001"}
    hotspots = sorted(
        (item for item in context.module_metrics if item.file_path in hotspot_paths),
        key=lambda item: (-item.coupling_score, item.file_path),
    )
    if hotspots:
        print(f"Coupling hotspots: {len(hotspots)}")
        for item in hotspots[:10]:
            print(f"  {item.file_path}: fan-in {item.fan_in}, fan-out {item.fan_out}, score {item.coupling_score}")


def _print_findings(context: ReportContext) -> None:
    print(f"Findings: {len(context.findings)}")
    for finding in context.findings:
        location = f":{finding.line}" if finding.line else ""
        print(f"  [{finding.severity}] {finding.rule_id} {finding.file_path}{location}: {finding.message}")


def _print_git_history(history) -> None:
    print(f"Git history (last {history.since_days} days):")
    print(f"  Commits: {history.commit_count}; files changed: {history.files_changed}")
    print(f"  Churn: +{history.additions} / -{history.deletions} lines")
    for item in history.hotspots:
        print(f"  {item.path}: {item.commits} commits, +{item.additions}/-{item.deletions} lines")


def _print_history_comparison(comparison) -> None:
    print("Quality history:")
    print(f"  Recorded runs: {comparison['recorded_runs']}")
    if comparison["previous_run"]:
        for label, key in (("Health score", "health_score_delta"), ("Findings", "finding_count_delta"), ("Files", "file_count_delta"), ("Lines", "total_lines_delta")):
            print(f"  {label} change: {comparison[key]:+d}")
    else:
        print("  First snapshot for this repository.")


def _print_baseline_comparison(comparison) -> None:
    delta = comparison["health_score_delta"]
    sign = "+" if delta > 0 else ""
    print("Baseline comparison:")
    print(f"  New findings: {comparison['new_finding_count']}")
    print(f"  Resolved findings: {comparison['resolved_finding_count']}")
    print(f"  Health score change: {sign}{delta} ({comparison['previous_health_score']} -> {comparison['current_health_score']})")


def print_text_report(args: argparse.Namespace, result, context: ReportContext, baseline_comparison=None, history_comparison=None) -> None:
    print(f"RepoMind analysis: {context.root}")
    print(f"Source files: {len(result.files)}")
    print(f"Total lines:  {context.total_lines}")
    for language, count in context.languages:
        print(f"  {language}: {count} file(s)")
    print(f"Python symbols: {len(context.symbols)}")
    print(f"Python modules measured: {len(context.module_metrics)}")
    _print_coupling_hotspots(context)
    print(f"Python imports: {len(context.raw_imports)}")
    print(f"Internal dependencies: {len(context.internal_dependencies)}")
    print(f"Unresolved local imports: {context.unresolved_import_count}")
    _print_findings(context)
    if not context.languages:
        print("No supported source files found.")
    if getattr(args, "git_history", False):
        _print_git_history(args.git_history_summary)
    if history_comparison is not None:
        _print_history_comparison(history_comparison)
    if baseline_comparison is not None:
        _print_baseline_comparison(baseline_comparison)

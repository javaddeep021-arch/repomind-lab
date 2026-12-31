import argparse
import json
from collections import Counter
from pathlib import Path

from repomind.application.use_cases.analyze_repository import analyze_repository
from repomind.reporting.dependency_graph import render_dependency_graph_dot


def main() -> int:
    parser = argparse.ArgumentParser(prog="repomind", description="Inspect a source repository locally.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    analyze = subparsers.add_parser("analyze", help="Scan source files.")
    analyze.add_argument("path", nargs="?", default=".")
    analyze.add_argument("--json", action="store_true", help="Print JSON.")
    analyze.add_argument(
        "--graph-dot",
        metavar="FILE",
        help="Write the internal dependency graph as a Graphviz DOT file.",
    )
    args = parser.parse_args()

    try:
        result = analyze_repository(Path(args.path))
    except (FileNotFoundError, NotADirectoryError) as error:
        print(f"error: {error}")
        return 2

    languages = Counter(item.language for item in result.files)
    total_lines = sum(item.line_count for item in result.files)
    raw_imports = [item for item in result.dependencies if item.kind != "internal-python-import"]
    internal = [item for item in result.dependencies if item.kind == "internal-python-import"]

    if args.graph_dot:
        graph_path = Path(args.graph_dot).expanduser()
        try:
            graph_path.parent.mkdir(parents=True, exist_ok=True)
            graph_path.write_text(render_dependency_graph_dot(internal), encoding="utf-8")
        except OSError as error:
            print(f"error: could not write dependency graph: {error}")
            return 2
        print(f"Dependency graph written to: {graph_path.resolve()}")

    if args.json:
        print(json.dumps({
            "root": str(Path(args.path).expanduser().resolve()),
            "file_count": len(result.files),
            "total_lines": total_lines,
            "languages": dict(sorted(languages.items())),
            "files": [
                {"path": item.path.as_posix(), "language": item.language, "line_count": item.line_count}
                for item in result.files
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
        }, indent=2))
        return 0

    print(f"RepoMind analysis: {Path(args.path).expanduser().resolve()}")
    print(f"Source files: {len(result.files)}")
    print(f"Total lines:  {total_lines}")
    for language, count in sorted(languages.items()):
        print(f"  {language}: {count} file(s)")
    print(f"Python imports: {len(raw_imports)}")
    print(f"Internal dependencies: {len(internal)}")
    print(f"Findings: {len(result.findings)}")
    for finding in result.findings:
        location = f":{finding.line}" if finding.line else ""
        print(f"  [{finding.severity}] {finding.rule_id} {finding.file_path}{location}: {finding.message}")
    if not languages:
        print("No supported source files found.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

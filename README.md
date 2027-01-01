# RepoMind

A lightweight, local-first tool for inspecting source-code repositories. It discovers source files, identifies languages, counts lines, and extracts Python symbols, import dependencies, module-coupling metrics, function complexity, and configurable architecture-rule violations.

## Project status

Latest release: 0.19.0. See `CHANGELOG.md` for release notes.

Implemented:
- Source-file discovery with configurable excluded directories.
- Language identification and line counting.
- Python source decoding with PEP 263 encoding-cookie support and one AST parse per file and analysis run.
- Python import extraction using the standard-library AST parser.
- Resolution of imports that point to modules inside the scanned repository.
- Circular dependency detection using strongly connected components.
- Extraction of Python classes, functions, async functions, and methods with source locations.
- Per-production-module fan-in, fan-out, and combined coupling scores based on unique internal Python dependencies; conventional `tests/`, `test/`, `test_*.py`, and `*_test.py` modules are excluded from coupling metrics to prevent test imports from distorting production hotspots.
- Configurable `COUPLING001` warnings for modules whose combined fan-in and fan-out reaches the configured threshold; high fan-in may be legitimate and should be reviewed in context.
- Configurable `SIZE001` warnings for source files that reach a physical-line threshold, to help identify possible oversized modules without treating file length as proof of poor design.
- Configurable `GRAPH001` warnings for large, dense strongly connected dependency groups; sparse cycles remain covered by `CYC001`.
- Configurable `MOD001` decomposition candidates when a large Python module has several top-level declarations and multiple complex top-level functions; findings identify concrete extraction review points.
- Cyclomatic complexity scores for synchronous and asynchronous Python functions and methods, calculated safely from AST.
- JSON and Markdown complexity reports with low, moderate, high, and very high labels.
- A transparent 0–100 analysis health indicator based on finding severity.
- Configurable architecture dependency-direction checks. Invalid configuration is reported as a clear CLI error.
- Dependency graph export in Graphviz DOT format.
- Standalone HTML analysis reports with an embedded SVG dependency graph.
- Clickable graph nodes that jump to expandable module details, including imports, importers, fan-in, and fan-out.
- Deduplicated dependency edges for readable graph output.
- Syntax-error findings with file and line information.
- Shared report context for consistent summaries and ordering across text, JSON, Markdown, HTML, and optional PDF outputs.
- Lazy report rendering: only requested formats are generated, with PDF dependency preflight before any report file is written.
- Baseline comparison to identify newly introduced and resolved findings and track health-score changes between JSON snapshots.
- Optional Git history analysis for commit activity, changed-line churn, and high-churn file hotspots over a configurable time window.
- A provider-neutral multi-model review foundation with independent reviewer contracts and deterministic consensus over repeated findings; no model is contacted and no repository source is transmitted by this foundation alone.
- Unit tests for scanning, imports, symbol extraction, dependency resolution, cycle detection, graph export, module metrics, architecture rules, and all report formats.

## Analysis configuration

RepoMind loads an optional `repomind.json` from the repository root. Existing architecture-only files remain supported. Configuration files use schema version 1 (the version may be omitted for legacy files):

    {
      "config_version": 1,
      "scan": {
        "excluded_dirs": [".git", ".venv", "__pycache__", "node_modules"],
        "include": ["src/**/*.py"],
        "exclude": ["src/**/generated.py"],
        "max_source_file_bytes": 1000000
      },
      "architecture": {
        "layers": ["domain", "analysis", "application", "infrastructure", "reporting", "cli"]
      },
      "complexity": {
        "warning_threshold": 10,
        "error_threshold": 20
      },
      "coupling": {
        "warning_threshold": 8
      },
      "size": {
        "warning_threshold_lines": 500
      },
      "graph": {
        "min_component_size": 3,
        "min_density": 0.5
      },
      "decomposition": {
        "min_lines": 150,
        "min_top_level_symbols": 4,
        "min_complexity": 15
      }
    }

`scan.include` is optional; when non-empty, only matching repository-relative paths are scanned. Exclude patterns take precedence. `excluded_dirs` controls directory names omitted during traversal, and `max_source_file_bytes` limits individual source files. Complexity thresholds are positive integers, with the error threshold greater than the warning threshold. Invalid configuration is reported as a CLI error (exit code 2). `size.warning_threshold_lines` controls the physical source-line count that triggers `SIZE001` (default: 500). `graph.min_component_size` and `graph.min_density` control `GRAPH001` (defaults: 3 modules and 0.5 directed-edge density). Density is unique internal directed edges divided by `n × (n − 1)`; the component must also be strongly connected. This distinguishes dense groups from sparse cycles reported by `CYC001`. It is a review heuristic; generated code or cohesive data-heavy modules may legitimately be large. `coupling.warning_threshold` controls the combined unique fan-in plus fan-out count that triggers `COUPLING001` (default: 8). This is a review heuristic, not a quality verdict: highly reused modules can legitimately have high fan-in. `decomposition.min_lines`, `decomposition.min_top_level_symbols`, and `decomposition.min_complexity` control `MOD001` (defaults: 150 physical lines, 4 top-level declarations, and 15 cyclomatic complexity). A finding requires all three signals plus at least two complex top-level functions; it names the functions and their locations as review points. This is a conservative heuristic, not proof that the functions lack cohesion or should be split. `repomind.example.json` is the complete starter template.

The architecture layer list is ordered from innermost to outermost. A layer may depend on itself or any earlier layer, but not on a later layer. RepoMind reports an `ARCH001` warning when an internal Python dependency points outward, and a `CYC001` warning for circular dependencies. `ARCH001` was previously also used for cycles; cycle findings now use `CYC001`. JSON reports use schema version 1 and distinguish raw `imports` from resolved internal `dependencies` (`raw_imports` remains a compatibility alias in Python). Files that do not belong to a configured layer are ignored. If no configuration file defines architecture layers, architecture checks are disabled.

## Requirements

Python 3.10 or newer.

## Setup

    python3 -m venv .venv
    . .venv/bin/activate
    python -m pip install -e ".[dev]"

For PDF report support, install the optional extra:

    python -m pip install -e ".[dev,pdf]"

## Usage

Analyze a repository (automatically loading `repomind.json` when present):

    repomind analyze .

Limit analysis to matching paths (repeat flags to add patterns):

    repomind analyze . --include "src/**/*.py" --exclude "src/**/generated.py"

Load a specific configuration file:

    repomind analyze . --config config/repomind.json

Print a JSON report including symbols, module metrics, and per-function complexity:

    repomind analyze . --json

Save a baseline snapshot, then compare future analyses against it:

    mkdir -p reports
    repomind analyze . --json > reports/baseline.json
    repomind analyze . --baseline reports/baseline.json --json

Baseline comparison reports new and resolved findings plus the health-score delta. Finding identity uses rule ID, repository-relative file path, and message; line-number-only changes do not count as new findings. Baselines must use the same JSON schema version as the current RepoMind release.

Summarize committed Git activity from the last 90 days (requires a Git repository):

    repomind analyze . --git-history

Choose a different history window and include the metrics in JSON:

    repomind analyze . --git-history --git-history-days 180 --json

Git history analysis is read-only and counts committed changes only; uncommitted working-tree edits are not included. Binary-file changes are counted as commits touching a file but excluded from added/deleted line totals.

Track quality over repeated analysis runs with a local append-only JSONL history file:

    repomind analyze . --history .repomind/quality-history.jsonl
    repomind analyze . --history .repomind/quality-history.jsonl --json

The first run records a starting snapshot. Later runs compare health score, finding count, source-file count, and total source lines with the latest snapshot for the same repository. The history file is opt-in, remains local, and is not created during ordinary analysis. Keep it outside scanned source directories when practical; malformed or unsupported records are rejected rather than silently overwritten.

Write a Markdown report:

    repomind analyze . --markdown reports/analysis.md

Write a standalone HTML report with a clickable dependency graph:

    repomind analyze . --html reports/analysis.html

Write a PDF summary report (requires the optional `pdf` extra):

    repomind analyze . --pdf reports/analysis.pdf

Export the internal dependency graph:

    repomind analyze . --graph-dot reports/dependencies.dot

The DOT file can be rendered with Graphviz:

    dot -Tpng reports/dependencies.dot -o reports/dependencies.png

## Function complexity

RepoMind calculates cyclomatic complexity for each Python function and method using the standard-library AST parser. Each function starts at 1; decision points such as branches, loops, exception handlers, conditional expressions, boolean operators, assertions, comprehension generators and filters, and additional `match` cases increase the score. Nested functions are measured independently.

Complexity labels are descriptive: low (1–5), moderate (6–10), high (11–20), and very high (21+). The numeric score is authoritative.

Python source is inspected with the standard-library AST parser. RepoMind never imports or executes scanned project code. Source discovery recognizes Python, JavaScript/TypeScript, Java, Kotlin, Go, Rust, C/C++, C#, Ruby, PHP, Swift, Shell, and SQL extensions. At present, semantic import, symbol, and complexity analysis is Python-only; other recognized languages receive inventory and line-count reporting. Files above the configured size limit and unreadable files are excluded from deep analysis.

## Analysis health score

The Markdown report includes a 0–100 triage indicator. Each error finding deducts 10 points, each warning deducts 5, and each info finding deducts 1; the score is clamped at zero. Labels are excellent (90–100), good (75–89), needs attention (50–74), and critical (0–49). This indicator summarizes reported findings only; it is not a complete measure of maintainability, correctness, or security.

## Tests

    python -m pytest

The development test suite includes coverage for the domain, analysis, and application core, with an 80% minimum gate. CI tests Python 3.10–3.13 and installs the optional PDF dependency.

## Principles

- Local-first: source code stays on the user's machine.
- Read-only analysis: scanned source files are never modified. Reports are written only to explicitly requested output paths.
- Safe parsing: Python source is parsed, never imported or executed.
- Small core: no mandatory runtime third-party dependencies; PDF support is optional.
- Testable: filesystem and analysis behavior are covered by unit tests.

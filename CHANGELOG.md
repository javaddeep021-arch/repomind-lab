# Changelog

All notable RepoMind changes are documented here.

## [0.17.0] — 2027-01-01

### Changed
- Decompose Python dependency resolution into focused module-index, import-target, and unresolved-import helpers.
- Preserve dependency resolution behavior while reducing cyclomatic complexity in the analysis pipeline.
- Add regression tests for multi-level relative imports, non-Python imports, duplicate unresolved imports, and root package initializers.

## [0.18.0] — 2027-01-01

### Changed
- Extract versioned JSON configuration parsing and validation into focused helpers.
- Reduce `AnalysisConfig.from_file` complexity while preserving schema-v1 and legacy architecture-only configuration behavior.
- Use dataclass replacement when applying CLI include/exclude patterns to avoid fragile positional reconstruction.

### Tests
- Add coverage for malformed files, invalid config sections, scan patterns, architecture layers, and threshold types.

## [0.19.0] — 2027-01-01

### Added
- Optional `--git-history` analysis of committed repository activity over a configurable day window.
- Git churn summary with commit count, changed-file count, added/deleted lines, and deterministic high-churn file hotspots.
- `--git-history-days` to configure the history window; binary-file numstat entries are excluded from line churn.

## [0.20.0] — 2027-01-01

### Added
- Optional `--history FILE` append-only JSONL snapshots for longitudinal repository quality tracking.
- Compare health score, finding count, source-file count, and total source lines with the latest snapshot for the same repository.
- Validate history records and preserve separate timelines when one history file tracks multiple repositories.

### Changed
- Keep historical tracking opt-in; ordinary analysis remains free of additional filesystem writes.

## [Unreleased]

### Changed
- Document the public `analyze_repository` API contract, including configuration precedence and read-only behavior.
- Reject invalid public API configuration objects with a clear `TypeError` before analysis starts.
- Split CLI orchestration from report presentation and extract focused helpers for analysis, Git history, and comparisons.
- Decompose text report sections into dedicated printers; CLI self-analysis now reports zero findings.

### Added
- Introduce provider-neutral contracts for independent model reviews and deterministic multi-reviewer finding consensus.
- Reject duplicate reviewer identities before adapter calls, validate agreement thresholds up front, and verify returned identities match configured reviewers.
- Prevent a single reviewer from inflating agreement through duplicate findings; keep the review foundation network-free, with provider adapters and explicit source-sharing controls deferred.

- Explore richer historical metrics, trend visualizations, and additional language analyzers.

## [0.16.0] — 2027-01-01

### Changed
- Split Python dependency resolution and circular-dependency detection into focused analysis modules.
- Keep the historical analysis.dependencies import path as a compatibility facade.
- Route the application pipeline directly through the focused analysis modules.

## [0.15.0] — 2027-01-01

### Added
- Configurable `MOD001` recommendations for reviewing module decomposition boundaries using file size, top-level declaration count, and multiple high-complexity top-level functions.
- Findings identify concrete function names, source lines, and complexity scores; the signal is explicitly heuristic.

## [0.14.0] — 2027-01-01

### Added
- Configurable `GRAPH001` warnings for dense strongly connected production-module groups.

## [0.13.0] — 2027-01-01

### Added
- Compare current findings against a saved JSON baseline; report new/resolved findings and health-score delta.
- Ignore line-only shifts when matching findings across snapshots.
- Configurable `COUPLING001` warnings for modules whose combined fan-in and fan-out reaches the configured threshold.
- Coupling scores in JSON, Markdown, HTML, and PDF reports; hotspot summary in CLI output.
- Configurable `SIZE001` warnings for source files at or above a physical-line threshold (default 500).
- Configurable `GRAPH001` warnings for strongly connected production-module groups meeting minimum size and directed-edge-density thresholds.

## [0.12.0] — 2027-01-01

### Added
- Versioned analysis configuration with include/exclude patterns and configurable thresholds.
- Single-pass Python source decoding and AST parsing with PEP 263 support.
- Shared report context, lazy report rendering, and PDF dependency preflight.
- Application ports, rule registry, severity enum, stable JSON schema, and hardened dependency resolution.
- GitHub Actions matrix, integration tests, and a core coverage gate.

### Changed
- Raw imports and resolved internal dependencies are now separate JSON fields.
- Circular dependency findings use `CYC001`; `ARCH001` is reserved for architecture layer direction.

### Migration notes
- JSON reports now include `schema_version: 1`, `imports`, `dependencies`, and `unresolved_imports`. Consumers that previously treated `dependencies` as both raw imports and resolved edges should read `imports` for raw Python imports.
- Circular dependency consumers should migrate from `ARCH001` to `CYC001`.

## [0.11.0] — Optional PDF Reporting

- Added optional PDF summaries through the `pdf` extra and `--pdf` CLI option.

## [0.10.0] — Interactive HTML Dependency Graph

- Added embedded SVG dependency graphs with clickable nodes and expandable module details.
- Added module import/importer details and fan-in/fan-out metrics to HTML reports.

## [0.9.0] — HTML Dependency Graph

- Added embedded SVG dependency graph rendering to standalone HTML reports.

## [0.8.0] — Python Complexity Analysis

- Added Python function complexity analysis, health scoring, and HTML reporting.
